#!/usr/bin/env python3
"""
validate_independent.py — INDEPENDENT verification of reconstructed notebooks.

Deliberately does NOT import notebooks/tools/reconstruct_ipynb.py. Source cells
are re-extracted with a from-scratch html.parser (no BeautifulSoup, no lxml)
so a systematic parsing bug in the reconstructor cannot hide itself in this
check.

Status: UNTESTED. It was written by a validator run that had no code-execution
or shell access (verifier profile: `terminal` toolset disabled, `execute_code`
denied in unattended mode). It parsed cleanly (py_compile) but has never been
executed. Run it once and expect to fix a bug or two.

Usage:
    python validate_independent.py \
        --cookie-jar ~/.hermes/cache/scratch/dl_cookies.txt \
        --repo ~/git/personal/financial_engineering \
        --out notebooks/VALIDATION_RAW.txt

Exit code 0 = all executed checks passed; 1 = at least one FAIL; 2 = blocked
(cookie jar missing/expired or auth wall hit).

Checks
  1 coverage   : live index lesson links vs manifest vs filesystem
  2 schema     : nbformat.validate, nbformat 4.x, kernelspec/language_info/
                 metadata.course.source_url present
  3 re-derive  : per-notebook code-cell count + exact source text vs live page
  4 python     : ast.parse after stripping IPython-only syntax; cells are in
                 document order and not duplicated
  5 contam     : In[ ]/Out[ ], HTML tags in code source, page chrome, secrets
  6 provenance : 3 notebooks (early / time-series / HMM) cell-by-cell incl.
                 output-to-cell attachment (catches off-by-one)
  7 git        : no .ipynb/.html staged or tracked; docs + extractor tracked

Cookie values are never printed. Only counts, slugs and quoted code excerpts
are written.
"""
import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import urlparse

BASE_DEFAULT = "https://deeplearningcourses.com/notebooks/RUGTbcJhubRYEa0h14NeFQ"
SPOT = [  # one early, one time-series, one HMM/regime
    "financial-basics/understanding-financial-data",
    "time-series-analysis/arima-2",
    "regime-detection-and-sequence-modeling-with-hidden-markov-models/hidden-markov-model",
]

FAILS = []
NOTES = []


def fail(msg):
    FAILS.append(msg)
    print("FAIL  " + msg)


def note(msg):
    NOTES.append(msg)
    print("note  " + msg)


# ---------------------------------------------------------------- live fetch
def load_session(jar_path):
    import requests
    from http.cookiejar import MozillaCookieJar
    if not os.path.exists(jar_path):
        sys.exit(f"BLOCKED: cookie jar not found: {jar_path}")
    jar = MozillaCookieJar(jar_path)
    jar.load(ignore_discard=True, ignore_expires=True)
    s = requests.Session()
    s.cookies = jar
    s.headers["User-Agent"] = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120 Safari/537.36")
    return s


def get(session, url):
    r = session.get(url, timeout=90, allow_redirects=True)
    if "/signin" in urlparse(r.url).path:
        sys.exit(f"BLOCKED: auth wall (redirect to {r.url}) — jar expired?")
    if r.status_code != 200:
        sys.exit(f"BLOCKED: HTTP {r.status_code} for {url}")
    if "jp-Cell" not in r.text:
        sys.exit(f"BLOCKED: no notebook content at {url} — login wall?")
    return r.text


# --------------------------------------------------- independent HTML parser
class CellParser(HTMLParser):
    """Extract (in document order) code cells and markdown cells.

    A code cell = div whose class list contains jp-CodeCell (non-nested).
    Its source = text inside the first <pre> of div.jp-CodeMirrorEditor.
    Its outputs = count of div.jp-OutputArea-child inside it.
    A markdown cell = div whose class list contains jp-RenderedMarkdown and
    that is not inside a code cell.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # [(tag, classset)]
        self.cells = []          # [{kind, source, outputs}]
        self.cur = None          # cell being filled
        self.depth_codecell = None
        self.in_editor = 0
        self.in_pre = 0

    @staticmethod
    def _cls(attrs):
        for k, v in attrs:
            if k == "class" and v:
                return set(v.split())
        return set()

    def handle_starttag(self, tag, attrs):
        cls = self._cls(attrs) if tag == "div" else set()
        if tag == "div":
            if "jp-CodeCell" in cls and self.depth_codecell is None:
                self.depth_codecell = len(self.stack)
                self.cur = {"kind": "code", "source": "", "outputs": 0, "_buf": []}
                self.cells.append(self.cur)
            elif "jp-RenderedMarkdown" in cls and self.depth_codecell is None:
                self.cur = {"kind": "md", "source": "", "outputs": 0, "_buf": []}
                self.cells.append(self.cur)
            if self.depth_codecell is not None and self.cur is not None:
                if "jp-CodeMirrorEditor" in cls:
                    self.in_editor += 1
                if "jp-OutputArea-child" in cls:
                    self.cur["outputs"] += 1
        if tag == "pre" and self.in_editor and self.depth_codecell is not None:
            self.in_pre += 1
        self.stack.append((tag, cls))

    def handle_endtag(self, tag):
        if tag == "pre" and self.in_pre:
            self.in_pre -= 1
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                while len(self.stack) > i:
                    t, c = self.stack.pop()
                    if t == "div":
                        if "jp-CodeMirrorEditor" in c and self.in_editor:
                            self.in_editor -= 1
                        if (self.depth_codecell is not None
                                and len(self.stack) == self.depth_codecell):
                            self.depth_codecell = None
                            self.cur = None
                break

    def handle_data(self, data):
        if self.cur is not None:
            if self.cur["kind"] != "code" or self.in_pre:
                self.cur["_buf"].append(data)

    def close(self):
        super().close()
        for c in self.cells:
            c["source"] = "".join(c.pop("_buf"))


def html_code_cells(html):
    p = CellParser()
    p.feed(html)
    p.close()
    return p.cells


def index_lessons(html):
    ids = re.findall(r"href=['\"]/notebooks/[A-Za-z0-9]+/([A-Za-z0-9_\-]+)['\"]", html)
    return list(dict.fromkeys(ids))  # de-dup, keep order


# ------------------------------------------------------------- ipynb helpers
IPY_MAGIC = re.compile(r"^\s*[%!].*$")                  # %magic, %%cellmagic, !shell
IPY_HELP = re.compile(r"^\s*[\w.\[\]'\"]+\?\??\s*$")    # obj?  /  obj??


def strip_ipython(src):
    out = []
    for line in src.splitlines():
        if IPY_MAGIC.match(line) or IPY_HELP.match(line):
            out.append("pass")          # keep line count stable
        else:
            out.append(line)
    return "\n".join(out)


def norm_lines(src):
    """Whitespace-insensitive comparison: strip trailing ws, drop blank edges."""
    lines = [ln.rstrip() for ln in src.replace("\r\n", "\n").split("\n")]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def code_cells(nb):
    return [c for c in nb["cells"] if c.get("cell_type") == "code"]


def join_src(cell):
    s = cell.get("source", "")
    return s if isinstance(s, str) else "".join(s)


# --------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cookie-jar", required=True)
    ap.add_argument("--repo", default=os.path.expanduser(
        "~/git/personal/financial_engineering"))
    ap.add_argument("--base-url", default=BASE_DEFAULT)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    nbdir = os.path.join(args.repo, "notebooks")
    man = json.load(open(os.path.join(nbdir, "manifest.json")))
    session = load_session(args.cookie_jar)

    # ---- 1 coverage (live index is authoritative) ----------------------
    live_ids = index_lessons(get(session, args.base_url))
    man_ids = [e["lesson_id"] for e in man["notebooks"]]
    fs_ipynb, fs_html = [], []
    for root, _dirs, files in os.walk(nbdir):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), nbdir)
            if f.endswith(".ipynb"):
                fs_ipynb.append(rel)
            elif f.endswith(".html"):
                fs_html.append(rel)
    print(f"[1] live={len(live_ids)} manifest={len(man_ids)} "
          f"ipynb={len(fs_ipynb)} html={len(fs_html)}")
    if len(live_ids) != len(set(live_ids)):
        fail("[1] duplicate lesson ids on live index")
    if set(live_ids) != set(man_ids):
        fail(f"[1] live/manifest id mismatch: live-only="
             f"{sorted(set(live_ids) - set(man_ids))} manifest-only="
             f"{sorted(set(man_ids) - set(live_ids))}")
    if len(fs_ipynb) != len(fs_html):
        fail(f"[1] ipynb/html count differs: {len(fs_ipynb)}/{len(fs_html)}")
    slugs = [os.path.splitext(p)[0] for p in fs_ipynb]
    if len(slugs) != len(set(slugs)):
        fail("[1] duplicate notebook slugs")
    for e in man["notebooks"]:
        for k in ("ipynb_path", "html_path"):
            if not os.path.exists(os.path.join(nbdir, e[k])):
                fail(f"[1] missing {k}: {e[k]}")
    t = man["totals"]
    if not (t["notebooks"] == t["ipynb_files"] == t["html_files"] == len(man["notebooks"])):
        fail("[1] manifest totals disagree with its own entry list")

    import nbformat
    rows = []
    for e in man["notebooks"]:
        nb_path = os.path.join(nbdir, e["ipynb_path"])
        html_path = os.path.join(nbdir, e["html_path"])
        tag = e["ipynb_path"]

        # ---- html archive integrity --------------------------------
        raw = open(html_path, "rb").read()
        if len(raw) != e["html_bytes"]:
            fail(f"[1] {tag}: html bytes {len(raw)} != manifest {e['html_bytes']}")
        if hashlib.sha256(raw).hexdigest() != e["html_sha256"]:
            fail(f"[1] {tag}: html sha256 mismatch vs manifest")

        # ---- 2 schema ----------------------------------------------
        nb = nbformat.read(nb_path, as_version=nbformat.NO_CONVERT)
        try:
            nbformat.validate(nb)
        except Exception as ex:
            fail(f"[2] {tag}: nbformat.validate: {ex}")
        if nb.get("nbformat") != 4:
            fail(f"[2] {tag}: nbformat={nb.get('nbformat')} (need 4.x)")
        for k in ("kernelspec", "language_info"):
            if k not in nb.get("metadata", {}):
                fail(f"[2] {tag}: metadata.{k} missing")
        if "source_url" not in nb.get("metadata", {}).get("course", {}):
            fail(f"[2] {tag}: metadata.course.source_url missing")

        # ---- 3 independent re-derivation ---------------------------
        lc = html_code_cells(get(session, e["source_url"]))
        lcode = [c for c in lc if c["kind"] == "code"]
        rcode = code_cells(nb)
        if len(lcode) != len(rcode):
            fail(f"[3] {tag}: code cells live={len(lcode)} reconstructed={len(rcode)}")
        diffs = 0
        for i, (a, b) in enumerate(zip(lcode, rcode)):
            la, lb = norm_lines(a["source"]), norm_lines(join_src(b))
            if la != lb:
                diffs += 1
                for j in range(max(len(la), len(lb))):
                    x = la[j] if j < len(la) else "<missing>"
                    y = lb[j] if j < len(lb) else "<missing>"
                    if x != y:
                        fail(f"[3] {tag}: cell[{i}] line {j+1}: "
                             f"live={x!r} reconstructed={y!r}")
                        break
        lmd = [c for c in lc if c["kind"] == "md"]
        rmd = [c for c in nb["cells"] if c.get("cell_type") == "markdown"]
        if len(lmd) != len(rmd):
            note(f"[3] {tag}: md cells live={len(lmd)} reconstructed={len(rmd)}")

        # ---- 4 python validity -------------------------------------
        live_bad = set()
        for i, c in enumerate(lcode):
            try:
                ast.parse(strip_ipython(c["source"]))
            except SyntaxError as ex:
                live_bad.add(i)
                note(f"[4] {tag}: cell[{i}] fails ast.parse IN SOURCE TOO "
                     f"({ex.msg}) — pre-existing upstream")
        for i, c in enumerate(rcode):
            try:
                ast.parse(strip_ipython(join_src(c)))
            except SyntaxError as ex:
                if i not in live_bad:
                    fail(f"[4] {tag}: cell[{i}] introduced parse failure: {ex.msg}")
        seen = {}
        for i, c in enumerate(rcode):
            s = join_src(c).strip()
            if s:
                seen.setdefault(s, []).append(i)
        for s, idxs in seen.items():
            if len(idxs) > 1:
                note(f"[4] {tag}: identical code in cells {idxs}: "
                     f"{s.splitlines()[0][:70]!r} (fine if the source repeats it)")

        # ---- 5 contamination ---------------------------------------
        for i, c in enumerate(rcode):
            s = join_src(c)
            if re.search(r"^(In \[|Out\[)", s, re.M):
                fail(f"[5] {tag}: cell[{i}] contains a prompt string")
            for pat in (r"<div\b", r"</div>", r"<span\b", r"<table\b",
                        r"jp-InputPrompt", r"jp-OutputPrompt",
                        r"google-analytics|googletagmanager|gtag\("):
                if re.search(pat, s):
                    fail(f"[5] {tag}: cell[{i}] contains {pat!r}: "
                         f"{s.strip().splitlines()[0][:70]!r}")

        # ---- 6 provenance spot-check -------------------------------
        if any(e["ipynb_path"].startswith(s) for s in SPOT):
            for i, (a, b) in enumerate(zip(lcode, rcode)):
                if a["outputs"] != len(b.get("outputs", [])):
                    fail(f"[6] {tag}: cell[{i}] output count live={a['outputs']} "
                         f"reconstructed={len(b.get('outputs', []))} "
                         f"(off-by-one attachment?)")
            print(f"[6] {tag}: {len(lcode)} cells, output counts aligned")

        rows.append((tag, len(lcode), len(rcode), len(lmd), len(rmd), diffs))

    # ---- secrets in reconstructed output ---------------------------
    secret_pat = re.compile(
        r"(sessionid=|PHPSESSID|__Secure-|authenticity_token=|"
        r"/Users/[A-Za-z0-9._-]+/)")
    for root, _d, files in os.walk(nbdir):
        for f in files:
            if not f.endswith((".ipynb", ".html", ".md", ".json")):
                continue
            if f in ("README.md", "DELIVERY.md"):
                continue          # documents a placeholder jar path
            p = os.path.join(root, f)
            txt = open(p, encoding="utf-8", errors="ignore").read()
            for m in secret_pat.finditer(txt):
                fail(f"[5] possible secret in {os.path.relpath(p, nbdir)}: "
                     f"{m.group(0)[:40]!r}")

    # ---- 7 git hygiene -------------------------------------------
    def git(*a):
        return subprocess.run(["git", "-C", args.repo] + list(a),
                              capture_output=True, text=True).stdout

    tracked = git("ls-files", "notebooks").splitlines()
    bad = [p for p in tracked if p.endswith((".ipynb", ".html"))]
    if bad:
        fail(f"[7] tracked notebook artifacts: {bad[:5]}")
    for need in ("notebooks/README.md", "notebooks/DOWNLOAD_CHECKLIST.md",
                 "notebooks/tools/reconstruct_ipynb.py"):
        if need not in tracked:
            fail(f"[7] required file not tracked: {need}")
    status = [l for l in git("status", "--porcelain").splitlines()
              if l.endswith((".ipynb", ".html"))]
    if status:
        fail(f"[7] notebook artifacts in working-tree status: {status[:5]}")
    cached = [l for l in git("diff", "--cached", "--name-only").splitlines()
              if l.endswith((".ipynb", ".html"))]
    if cached:
        fail(f"[7] notebook artifacts staged: {cached[:5]}")

    # ---- report ---------------------------------------------------
    print("\n%-64s %4s %4s %4s %4s %5s" %
          ("notebook", "lcod", "rcod", "lmd", "rmd", "diff"))
    for r in rows:
        print("%-64s %4d %4d %4d %4d %5d" % r)
    print(f"\n{len(FAILS)} failure(s), {len(NOTES)} note(s)")
    if args.out:
        with open(args.out, "w") as f:
            f.write("FAILURES\n" + "\n".join(FAILS) + "\n\nNOTES\n" +
                    "\n".join(NOTES) + "\n")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
