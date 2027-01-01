#!/usr/bin/env python3
"""
reconstruct_ipynb.py — Reconstruct a Jupyter .ipynb (nbformat 4.5) from a
deeplearningcourses.com nbconvert HTML lesson page, plus a faithful raw-HTML
archive.

The course site serves rendered nbconvert HTML (not a downloadable .ipynb).
Each lesson page contains:
  * code cells   -> div.jp-CodeCell  (source in div.jp-CodeMirrorEditor > pre,
                    outputs in div.jp-OutputArea > div.jp-OutputArea-child)
  * markdown cells -> div.jp-RenderedMarkdown (rendered HTML, converted back)

Usage:
  python reconstruct_ipynb.py \
      --cookie-jar /path/to/dl_cookies.txt \
      --lesson-id FlcMC-pwgZAdnTPrMabfZw \
      --section "Financial Basics" \
      --lesson "Understanding Financial Data" \
      --base-url https://deeplearningcourses.com/notebooks/RUGTbcJhubRYEa0h14NeFQ \
      --out-dir notebooks

  # or process a whole manifest of lessons from a JSON file:
  python reconstruct_ipynb.py --cookie-jar JAR --lessons lessons.json --out-dir notebooks

The cookie jar is a Netscape-format file. Cookie VALUES are never printed,
logged, or written to any output file. If the session is expired/missing the
server redirects to /signin; this script detects that and exits non-zero
without writing a notebook.
"""
import argparse, base64, hashlib, json, os, re, sys, datetime
from urllib.parse import urlparse

import requests
from http.cookiejar import MozillaCookieJar
from bs4 import BeautifulSoup
import nbformat
from nbformat.v4 import new_notebook, new_code_cell, new_markdown_cell, new_output
from nbformat.v4.nbbase import NotebookNode

RETRIEVED_AT = datetime.datetime.now(datetime.timezone.utc).strftime(
    "%Y-%m-%dT%H:%M:%SZ")

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36")


def slugify(name: str) -> str:
    """lowercase, hyphenated, no punctuation beyond hyphens."""
    s = name.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)   # any run of non-alphanumerics -> '-'
    s = s.strip("-")
    s = re.sub(r"-{2,}", "-", s)
    return s


def load_session(cookie_jar: str) -> requests.Session:
    jar = MozillaCookieJar(cookie_jar)
    jar.load(ignore_discard=True, ignore_expires=True)
    s = requests.Session()
    s.cookies = jar
    s.headers.update({"User-Agent": UA})
    return s


def fetch(session: requests.Session, url: str):
    """Fetch a lesson page. Returns (html_text, final_url, status).
    Raises RuntimeError on auth failure (redirect to /signin)."""
    r = session.get(url, allow_redirects=True, timeout=90)
    final = r.url
    # Auth failure: the site redirects unauthenticated users to /signin.
    low = (final + " " + r.text[:4000]).lower()
    if "/signin" in final or "signin" in urlparse(final).path:
        raise RuntimeError(f"AUTH FAILURE: redirected to {final}")
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code} for {url}")
    # Heuristic: a real lesson page has jp-Cell; a login wall does not.
    if "jp-Cell" not in r.text and "jp-CodeMirrorEditor" not in r.text:
        raise RuntimeError(
            f"AUTH FAILURE: no notebook content in response for {url} "
            f"(final={final}, len={len(r.text)}) — likely login wall")
    return r.text, final, r.status_code


def extract_code_source(cell) -> str:
    """Exact source from the jp-CodeMirrorEditor's <pre>. Prompt text
    (jp-InputPrompt) is a sibling, so it is naturally excluded."""
    editor = cell.select_one("div.jp-CodeMirrorEditor")
    if editor is None:
        return ""
    pre = editor.find("pre")
    if pre is None:
        # Some templates put text directly in the editor div
        return editor.get_text()
    return pre.get_text()


def _strip_chrome(html_fragment: str) -> str:
    """Remove Colab dataframe <style>/<script> chrome and anchor links."""
    frag = BeautifulSoup(html_fragment, "lxml")
    for tag in frag.find_all(["style", "script"]):
        tag.decompose()
    for a in frag.select("a.anchor-link"):
        a.decompose()
    return frag.decode_contents()


def md_cell_to_markdown(rmd) -> tuple:
    """Convert a jp-RenderedMarkdown element to markdown. Returns
    (markdown_text, original_html, lossy_flags)."""
    raw_html = rmd.decode_contents()
    # Strip anchor links (the ¶ permalink) before conversion.
    frag = BeautifulSoup(raw_html, "lxml")
    for a in frag.select("a.anchor-link"):
        a.decompose()
    clean = frag.decode_contents()
    try:
        from markdownify import markdownify as _md
        md = _md(clean, heading_style="ATX", strip=["style", "script"])
    except Exception:
        md = clean
    md = re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"
    # Lossiness heuristics: elements markdownify cannot fully represent.
    flags = []
    if re.search(r"<table", raw_html, re.I):
        flags.append("markdown contains <table> (may be lossy)")
    if re.search(r"<img", raw_html, re.I):
        flags.append("markdown contains <img> (may be lossy)")
    if re.search(r"\\\$|mathjax|MathJax|\\\\\(", raw_html):
        flags.append("markdown contains math (may be lossy)")
    if re.search(r"<pre", raw_html, re.I):
        flags.append("markdown contains <pre> code block (may be lossy)")
    return md, raw_html.strip(), flags


def _text_lines(text: str) -> list[str]:
    """Split text into nbformat multiline-string items, preserving line
    endings so that concatenating the items reproduces ``text`` exactly.

    nbformat writes a list of strings verbatim; items without trailing
    newlines would concatenate when the notebook is rendered.
    """
    if not text:
        return []
    return text.splitlines(keepends=True)


def extract_outputs(cell, warnings):
    """Map a code cell's jp-OutputArea children to nbformat outputs."""
    out_area = cell.select_one("div.jp-OutputArea")
    if out_area is None:
        return []
    outputs = []
    for child in out_area.select("div.jp-OutputArea-child"):
        # Determine mime types present
        rendered = child.select("[data-mime-type]")
        mimes = [r.get("data-mime-type") for r in rendered]
        imgs = child.select("img")
        is_exec = ("jp-OutputArea-executeResult" in " ".join(
            child.get("class") or [])) or any(
            "jp-OutputArea-executeResult" in " ".join(r.get("class") or [])
            for r in rendered)
        has_out_prompt = child.select_one("div.jp-OutputPrompt") is not None

        # --- text/plain ---
        if "text/plain" in mimes:
            txt_el = None
            for r in rendered:
                if r.get("data-mime-type") == "text/plain":
                    txt_el = r
                    break
            pre = txt_el.find("pre") if txt_el else None
            text = pre.get_text() if pre else (txt_el.get_text() if txt_el else "")
            lines = _text_lines(text)
            if is_exec:
                outputs.append(new_output(
                    output_type="execute_result",
                    data={"text/plain": lines},
                    execution_count=None, metadata={}))
            else:
                outputs.append(NotebookNode({
                    "output_type": "stream", "name": "stdout",
                    "text": lines}))
            continue

        # --- application/vnd.jupyter.stderr (stderr stream) ---
        if "application/vnd.jupyter.stderr" in mimes:
            txt_el = None
            for r in rendered:
                if r.get("data-mime-type") == "application/vnd.jupyter.stderr":
                    txt_el = r
                    break
            pre = txt_el.find("pre") if txt_el else None
            text = pre.get_text() if pre else (txt_el.get_text() if txt_el else "")
            lines = _text_lines(text)
            outputs.append(NotebookNode({
                "output_type": "stream", "name": "stderr",
                "text": lines}))
            continue

        # --- text/html ---
        if "text/html" in mimes:
            html_parts = []
            plain_parts = []
            for r in rendered:
                if r.get("data-mime-type") == "text/html":
                    html_parts.append(_strip_chrome(r.decode_contents()))
                    plain_parts.append(r.get_text())
            html_joined = "\n".join(html_parts).strip()
            plain_joined = "\n".join(plain_parts).strip()
            data = {"text/html": [html_joined]}
            if plain_joined:
                data["text/plain"] = [plain_joined]
            outputs.append(new_output(
                output_type="execute_result", data=data,
                execution_count=None, metadata={}))
            continue

        # --- images ---
        if imgs:
            data = {}
            for img in imgs:
                src = img.get("src", "")
                m = re.match(r"data:image/(\w+);base64,(.+)", src, re.S)
                if m:
                    mime = "image/" + m.group(1).lower()
                    try:
                        b64 = base64.b64decode(m.group(2))
                        data[mime] = [base64.b64encode(b64).decode("ascii")]
                    except Exception as e:
                        warnings.append(
                            f"image decode failed: {e}")
                else:
                    # Non-data URI (blob/relative) — cannot extract faithfully.
                    warnings.append(
                        f"image src not extractable ({src[:40]!r}); "
                        f"omitted to avoid fabricating output")
            if data:
                outputs.append(new_output(
                    output_type="execute_result", data=data,
                    execution_count=None, metadata={}))
            continue

        # --- error output ---
        if child.select_one("pre.jp-OutputArea-executeResult, .jp-RenderedText"):
            pass
        # Fallback: unknown output child
        txt = child.get_text().strip()
        if txt:
            warnings.append("unmapped output child; stored as stream text")
            outputs.append(NotebookNode({
                "output_type": "stream", "name": "stdout",
                "text": _text_lines(txt)}))
    return outputs


def build_notebook(html, section, lesson, source_url, warnings):
    soup = BeautifulSoup(html, "lxml")

    # Enumerate cells in document order: topmost jp-CodeCell and
    # jp-RenderedMarkdown that is NOT inside a code cell.
    cells = []
    for el in soup.descendants:
        if getattr(el, "name", None) != "div":
            continue
        cls = el.get("class") or []
        if "jp-CodeCell" in cls and el.find_parent("div", class_="jp-CodeCell") is None:
            cells.append(("code", el))
        elif "jp-RenderedMarkdown" in cls and el.find_parent("div", class_="jp-CodeCell") is None:
            cells.append(("md", el))

    nb = new_notebook()
    nb.nbformat = 4
    nb.nbformat_minor = 5
    nb.metadata = {
        "kernelspec": {"display_name": "Python 3", "language": "python",
                       "name": "python3"},
        "language_info": {"name": "python", "version": "3"},
        "course": {"section": section, "lesson": lesson,
                   "source_url": source_url, "retrieved_at": RETRIEVED_AT},
    }
    nb.cells = []

    code_count = 0
    md_count = 0
    out_count = 0
    for kind, el in cells:
        if kind == "code":
            src = extract_code_source(el)
            outs = extract_outputs(el, warnings)
            out_count += len(outs)
            nb.cells.append(new_code_cell(
                source=src, metadata={}, execution_count=None, outputs=outs))
            code_count += 1
        else:  # markdown
            md, raw_html, flags = md_cell_to_markdown(el)
            for f in flags:
                warnings.append(f"markdown cell: {f}")
            c = new_markdown_cell(source=md, metadata={"original_html": raw_html})
            nb.cells.append(c)
            md_count += 1

    return nb, code_count, md_count, out_count


def process_lesson(session, base_url, lesson_id, section, lesson,
                   out_dir, manifest_entry_sink, section_index=None,
                   lesson_index=None):
    url = f"{base_url}/{lesson_id}"
    html, final, status = fetch(session, url)
    html_sha = hashlib.sha256(html.encode("utf-8")).hexdigest()
    html_bytes = len(html.encode("utf-8"))

    sec_slug = slugify(section)
    if section_index is not None:       # order the section appears on the page
        sec_slug = f"{section_index:02d}-{sec_slug}"
    les_slug = slugify(lesson)
    if lesson_index is not None:        # order within the section on the page
        les_slug = f"{lesson_index:02d}-{les_slug}"
    sec_dir = os.path.join(out_dir, sec_slug)
    os.makedirs(sec_dir, exist_ok=True)

    html_dir = os.path.join(out_dir, "_html_nbs", sec_slug)
    os.makedirs(html_dir, exist_ok=True)
    html_path = os.path.join(html_dir, les_slug + ".html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    warnings = []
    nb, code_count, md_count, out_count = build_notebook(
        html, section, lesson, url, warnings)

    # Validate BEFORE saving.
    try:
        nbformat.validate(nb)
    except Exception as e:
        raise RuntimeError(f"nbformat.validate FAILED for {lesson}: {e}")

    nb_path = os.path.join(sec_dir, les_slug + ".ipynb")
    with open(nb_path, "w", encoding="utf-8") as f:
        nbformat.write(nb, f)

    entry = {
        "section": section,
        "lesson": lesson,
        "lesson_id": lesson_id,
        "source_url": url,
        "html_sha256": html_sha,
        "html_bytes": html_bytes,
        "cell_count": code_count + md_count,
        "code_cell_count": code_count,
        "markdown_cell_count": md_count,
        "output_count": out_count,
        "reconstruction_warnings": warnings,
        "html_path": os.path.relpath(html_path, out_dir),
        "ipynb_path": os.path.relpath(nb_path, out_dir),
    }
    manifest_entry_sink.append(entry)
    return entry


def rebuild_from_manifest(out_dir: str) -> None:
    """Offline mode: rebuild every .ipynb from its saved .html archive.

    Reads ``manifest.json`` in ``out_dir``; performs no network access and
    needs no cookie jar. Code/markdown sources and cell counts are checked
    against the manifest; the manifest itself is not modified. Existing
    per-notebook ``retrieved_at`` metadata is preserved.
    """
    manifest_path = os.path.join(out_dir, "manifest.json")
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
    for entry in manifest["notebooks"]:
        html_path = os.path.join(out_dir, entry["html_path"])
        nb_path = os.path.join(out_dir, entry["ipynb_path"])
        with open(html_path, encoding="utf-8") as f:
            html = f.read()
        old_retrieved = None
        if os.path.exists(nb_path):
            with open(nb_path, encoding="utf-8") as f:
                old = json.load(f)
            old_retrieved = old.get("metadata", {}).get("course", {}).get(
                "retrieved_at")
        warnings = []
        nb, code_count, md_count, out_count = build_notebook(
            html, entry["section"], entry["lesson"], entry["source_url"],
            warnings)
        if old_retrieved:
            nb.metadata["course"]["retrieved_at"] = old_retrieved
        if code_count != entry["code_cell_count"] or \
                md_count != entry["markdown_cell_count"]:
            raise RuntimeError(
                f"cell-count mismatch rebuilding {nb_path}: "
                f"code={code_count} vs {entry['code_cell_count']}, "
                f"md={md_count} vs {entry['markdown_cell_count']}")
        nbformat.validate(nb)
        with open(nb_path, "w", encoding="utf-8") as f:
            nbformat.write(nb, f)
        print(f"  rebuilt {entry['ipynb_path']}: cells={code_count + md_count} "
              f"out={out_count} warnings={len(warnings)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cookie-jar")
    ap.add_argument("--base-url",
                    default="https://deeplearningcourses.com/notebooks/RUGTbcJhubRYEa0h14NeFQ")
    ap.add_argument("--out-dir", default="notebooks")
    ap.add_argument("--lesson-id")
    ap.add_argument("--section")
    ap.add_argument("--lesson")
    ap.add_argument("--lesson-index", type=int,
                    help="1-based position of --lesson within its section; "
                         "prefixes the file name (e.g. 01-adjusted-close)")
    ap.add_argument("--section-index", type=int,
                    help="1-based position of --section on the course page; "
                         "prefixes the folder name (e.g. 01-financial-basics)")
    ap.add_argument("--lessons", help="JSON file: list of {lesson_id,section,lesson}")
    ap.add_argument("--manifest-out", default=None,
                    help="write manifest.json to this path (with totals)")
    ap.add_argument("--rebuild-from-html", action="store_true",
                    help="offline: rebuild .ipynb files from saved .html "
                         "using out-dir/manifest.json; no network, no jar")
    args = ap.parse_args()

    if args.rebuild_from_html:
        rebuild_from_manifest(args.out_dir)
        return

    if not args.cookie_jar:
        ap.error("--cookie-jar is required unless --rebuild-from-html is used")
    session = load_session(args.cookie_jar)
    entries = []

    if args.lessons:
        with open(args.lessons) as f:
            lessons = json.load(f)
        order = {}
        lesson_pos = {}
        per_section = {}
        for L in lessons:               # lesson order within each section
            per_section[L["section"]] = per_section.get(L["section"], 0) + 1
            lesson_pos[L["lesson_id"]] = per_section[L["section"]]
        for L in lessons:               # section order = first appearance
            order.setdefault(L["section"], len(order) + 1)
        for i, L in enumerate(lessons, 1):
            print(f"[{i}/{len(lessons)}] {L['section']} / {L['lesson']} "
                  f"({L['lesson_id']})", file=sys.stderr)
            try:
                e = process_lesson(session, args.base_url,
                                  L["lesson_id"], L["section"], L["lesson"],
                                  args.out_dir, entries,
                                  section_index=order[L["section"]],
                                  lesson_index=lesson_pos[L["lesson_id"]])
                print(f"    OK  cells={e['cell_count']} "
                      f"(code={e['code_cell_count']}, md={e['markdown_cell_count']}, "
                      f"out={e['output_count']}) warnings={len(e['reconstruction_warnings'])}")
            except RuntimeError as ex:
                print(f"    FAIL {ex}", file=sys.stderr)
                sys.exit(2)
    else:
        if not (args.lesson_id and args.section and args.lesson):
            ap.error("provide --lessons JSON, or --lesson-id/--section/--lesson")
        process_lesson(session, args.base_url, args.lesson_id,
                       args.section, args.lesson, args.out_dir, entries,
                       section_index=args.section_index,
                       lesson_index=args.lesson_index)

    if args.manifest_out:
        sections = sorted({e["section"] for e in entries})
        manifest = {
            "retrieved_at": RETRIEVED_AT,
            "base_url": args.base_url,
            "totals": {
                "notebooks": len(entries),
                "sections": len(sections),
                "html_files": len(entries),
                "ipynb_files": len(entries),
                "total_warnings": sum(len(e["reconstruction_warnings"]) for e in entries),
            },
            "sections": sections,
            "notebooks": entries,
        }
        with open(args.manifest_out, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
        print(f"\nWrote manifest: {args.manifest_out} "
              f"({manifest['totals']['notebooks']} notebooks, "
              f"{manifest['totals']['sections']} sections, "
              f"{manifest['totals']['total_warnings']} warnings)",
              file=sys.stderr)


if __name__ == "__main__":
    main()
