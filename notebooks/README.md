# Notebooks

This directory holds the course's Jupyter notebooks for **Financial
Engineering and Artificial Intelligence in Python** (Justin Schoen,
Deep Learning AI).

## Layout

```
notebooks/
  NN-<section>/NN-<lesson>.ipynb  reconstructed notebooks (nbformat 4.5)
  _html_nbs/NN-<section>/NN-<lesson>.html  raw saved lesson pages (archive / rebuild source)
  manifest.json                   per-notebook counts, hashes and paths
  tools/                          reconstruction + validation scripts
```

`NN` is the 1-based position on the course page: sections are numbered
across the course (`01-financial-basics`, `02-time-series-analysis`, ...)
and lessons within their section (`01-sma.ipynb`, `02-ewma-and-holt-winters.ipynb`, ...),
so everything sorts in lecture order.

## Where the notebooks live

The upstream course repository does **not** contain the notebooks (see
the top-level <../WHERE ARE THE NOTEBOOKS.txt>). This fork, however,
**does** commit the reconstructed `.ipynb` files and the raw `.html`
pages, kept for posterity. They are not synced from upstream; they were
reconstructed once from the course site and only change if you re-run
the tools below.

## Source URL

Download the notebooks from:

https://deeplearningcourses.com/notebooks/RUGTbcJhubRYEa0h14NeFQ

## Login required

That page is behind an **authenticated login** (a deeplearningcourses.com
account). Do **not** attempt to bypass the login wall or scrape the page
without auth.

The notebooks in this directory were reconstructed from the authenticated
pages using a **staged Netscape cookie jar** (a session cookie file
exported from a browser you are already signed into). The jar is kept
outside the repository (in the agent's scratch area, `chmod 600`) and is
**never** committed, logged, or copied into the repo. If the session
expires, the server redirects to `/signin`; the tool detects that and
refuses to write a notebook rather than scraping unauthenticated.

## Reconstruction tool

`tools/reconstruct_ipynb.py` reconstructs a Jupyter `.ipynb` (nbformat
4.5) from a rendered nbconvert HTML lesson page, and writes a faithful
raw-HTML archive under `_html_nbs/NN-<section>/`. The course site serves rendered HTML
(code cells as `div.jp-CodeCell` with `div.jp-CodeMirrorEditor` sources
and `div.jp-OutputArea` outputs; markdown cells as
`div.jp-RenderedMarkdown`), **not** a downloadable `.ipynb`, so this
tool is the only faithful way to recover the notebooks.

Single lesson:

```sh
python notebooks/tools/reconstruct_ipynb.py \
    --cookie-jar /path/to/dl_cookies.txt \
    --lesson-id FlcMC-pwgZAdnTPrMabfZw \
    --section "Financial Basics" \
    --section-index 1 \
    --lesson-index 1 \
    --lesson "Understanding Financial Data" \
    --base-url https://deeplearningcourses.com/notebooks/RUGTbcJhubRYEa0h14NeFQ \
    --out-dir notebooks
```

Whole batch from a JSON list of `{lesson_id, section, lesson}` objects,
writing a `manifest.json` with per-notebook counts and totals:

```sh
python notebooks/tools/reconstruct_ipynb.py \
    --cookie-jar /path/to/dl_cookies.txt \
    --lessons lessons.json \
    --out-dir notebooks \
    --manifest-out notebooks/manifest.json
```

Offline rebuild (no network, no cookie jar): rebuild every `.ipynb` from
the saved `.html` archives using `manifest.json`:

```sh
python notebooks/tools/reconstruct_ipynb.py \
    --rebuild-from-html --out-dir notebooks
```

Reconstruction rules (see the module docstring for the full spec):
code-cell source is taken verbatim from the `jp-CodeMirrorEditor`
`<pre>` (prompt text excluded, `execution_count: null`); `text/plain`
outputs map to `stream`/`execute_result`; `text/html` outputs keep the
HTML with Colab dataframe chrome stripped plus a plain-text fallback;
images are kept only when the `src` is a decodable data/blob URI
(otherwise a warning is recorded, never a fabricated output); markdown
cells are converted back to Markdown with the raw HTML preserved in
`metadata.original_html`. Every written `.ipynb` passes
`nbformat.validate` before it is saved.

The tool prints only progress and counts — **cookie values are never
printed, logged, or written to any output file.**

## Tracked in git

The `.ipynb` files and the `_html_nbs/` archive are committed to this fork
("added notebooks to repo for posterity"). `.gitignore` does not exclude
them. The authenticated cookie jar used to fetch them is **never**
committed; keep it outside the repo.

## Download checklist

See (<DOWNLOAD_CHECKLIST.md>) for a per-section checklist to work through
during the interactive download session.

## Staleness

This is a **fork** of the upstream course repository and may be **stale**
relative to upstream. The upstream author explicitly recommends cloning
(rather than forking) so you can `git pull` updates — see the top-level
(<../README.md>) ("Why you should not fork this repo"). Periodically check
upstream for updates.
