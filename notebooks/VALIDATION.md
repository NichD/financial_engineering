# Notebook reconstruction — independent validation (final run)

> **Note (2027-01-01):** This report is a point-in-time record. Since it was
> written the notebooks were committed to the repo, and the raw `.html`
> archives moved to `notebooks/_html_nbs/NN-<section>/`. References below to
> `.ipynb`/`.html` being ignored or untracked, and to html paths beside the
> notebooks, describe the state at validation time.

**Validator:** `verifier` profile, kanban task `t_d431a8c9` (independent of the producing worker `t_d358dfb0`).
**Run:** 2026-12-31. Fresh validator `validate_final.py` (written and executed this run; does not import `notebooks/tools/reconstruct_ipynb.py` and does not trust `manifest.json`) parsed every saved `.html` page with an independent BeautifulSoup walk, validated every `.ipynb` with `nbformat.validate` (nbformat 5.11.1), stripped IPython-only syntax and ran `ast.parse` on every code cell, and checked git state directly.
**Target:** `notebooks/` in `~/git/personal/financial_engineering`. All 46 `.ipynb`/`.html` files still carry mtime `2026-12-11 17:09` (unmodified since reconstruction; no notebook was edited by this run).
**Scope decision (user, 2026-12-31):** lesson count is **23** (spec's "25" was a miscount, closed); **live re-fetch is skipped** — authenticated cookie jar `/Users/nicholasdana/.hermes/cache/scratch/dl_cookies.txt` still does not exist (scratch pruned 2026-12-17; no `dl_cookies*` anywhere under `~/.hermes`), and unauthenticated request returns `HTTP 302 -> https://deeplearningcourses.com/signin`. Checks 3 and 6 live portions are **NOT RUN**; verdict is based on the offline checks, which pass. No cookie value was printed, copied, or written anywhere by this run.

## Final verdict: PASS (offline validation) — live re-fetch checks 3/6 NOT RUN

All executed checks pass (1, 2, 4, 5, 7, plus the offline source re-derivation and provenance proxies for 3 and 6), with **zero discrepancies** in cell counts, code source text, document order, schema, contamination, or git hygiene. No changes requested. Checks 3 and 6 were **not executed against the live site** by explicit user decision (2026-12-31); their pass verdicts below rest on the saved 2026-12-11 source HTML pages, which are the source of record for this run.

## Check results

| # | Check | Verdict | Evidence |
|---|-------|---------|----------|
| 1 | Coverage: 23 `.ipynb` + 23 `.html`, 9 sections, no orphans/dupes, manifest agrees | **PASS** | 23 `.ipynb` + 23 `.html`, 9 section dirs, 23/23 slug pairs, 0 orphans, 0 duplicates. Manifest totals `notebooks=23, sections=9, ipynb_files=23, html_files=23` agree with filesystem. Manifest lesson-id order equals the saved authenticated index (23 unique ids). Per user decision 2026-12-31, 23 is the complete set. |
| 2 | Schema: `nbformat.validate` on every `.ipynb`, nbformat 4.x, `kernelspec` + `language_info` + `metadata.course.source_url` | **PASS** | `nbformat.validate` passes **23/23**; all are nbformat `4.5`; `kernelspec`, `language_info`, and `metadata.course.source_url` present in all 23; `source_url` matches manifest and contains the lesson id in all 23. |
| 3 | Independent source re-derivation (fresh live fetch + independent parser) | **NOT RUN (live) / PASS (offline proxy)** | Live fetch skipped 2026-12-31 by user decision (jar absent; unauth 302 to `/signin`). Offline re-derivation from the saved 2026-12-11 `.html` with the fresh parser: **23/23 notebooks**, code-cell counts **776/776**, **byte-exact** code source match on all 776 code cells, document order identical per cell, **0 line-level diffs**. |
| 4 | Python validity: strip IPython-only syntax, `ast.parse`; document order, no dupes/dropped final lines | **PASS** | 776 code cells parsed after stripping `%magic`/`%%cellmagic`/`!shell`/`?help`: **0 failures** (so no reconstruction-introduced failure; nothing to compare back to source). Cell-type sequence (`code`/`markdown`) equals source on 23/23; 0 reconstruction-only duplicates; exact source comparison covers every line including final lines. |
| 5 | Contamination: prompt strings, HTML in code cells, page chrome, cookie values / absolute secret paths | **PASS** | 0 `In [`/`Out [` prompt strings in cell sources or outputs; 0 HTML tags in any code cell source; 0 `jp-*`/nav/footer/analytics markers in cells or outputs; whole-file scan of all 23 `.ipynb` + 23 `.html` for `/Users/nicholasdana`, `nicholasdana`, `dl_cookies`, `Netscape HTTP Cookie File`, `Cookie:`, `.hermes` → **0 hits**. |
| 6 | Provenance spot-check ×3 (early, time-series, HMM/regime), cell-by-cell + output attachment | **NOT RUN (live) / PASS (offline proxy)** | Live page unavailable (fetch skipped). Offline check against saved pages on `understanding-financial-data` (38 code cells), `arima-3` (40), `hidden-markov-model` (20): code source exact, output counts per cell aligned **29/29, 104/104, 11/11**, output-type sequence aligned per cell — **0 attachment mismatches, no off-by-one**. |
| 7 | Git hygiene: no `.ipynb`/`.html` staged or committed; `.gitignore` excludes them, keeps required files tracked | **PASS** (observations D4/D5) | `git status --porcelain`: only `M .gitignore`, `A notebooks/DOWNLOAD_CHECKLIST.md`, `A notebooks/README.md`, `A notebooks/tools/reconstruct_ipynb.py`. 0 `.ipynb`/`.html` staged, tracked (`git ls-files notebooks`), or in history (`git log --all -- '*.ipynb' '*.html'` empty). `check-ignore -q`: `.ipynb` ignored=true, README ignored=false, DOWNLOAD_CHECKLIST ignored=false; all 3 required files tracked. Extractor is ignored-but-tracked via force-add (D4). |

Aggregate: **5 PASS (1, 2, 4, 5, 7); 2 NOT-RUN-live with offline proxy PASS (3, 6); 0 FAIL.**

## Per-notebook cell counts (source vs reconstructed)

Source counts come from this run's independent parser of each saved `.html` page. `exact` = every code cell's joined source equals the page `<pre>` text exactly (all 776 exact; zero whitespace-only diffs). `outputs` = reconstructed output objects; mismatch column = cells whose output count differs from source. `md orig` = markdown cells whose `metadata.original_html` equals the page's rendered body. All 23 `html_sha256` and `html_bytes` matched `manifest.json` (recomputed with `hashlib.sha256`).

| # | Section | Notebook | code src / recon | md src / recon | code exact | outputs | output-cell mismatches | md orig | html sha/bytes = manifest | `nbformat.validate` |
|---|---------|----------|------------------|----------------|------------|---------|------------------------|---------|---------------------------|---------------------|
| 1 | Financial Basics | `financial-basics/understanding-financial-data.ipynb` | 38 / 38 | 1 / 1 | yes | 29 | 0 | 1/1 | yes | pass |
| 2 | Financial Basics | `financial-basics/adjusted-close.ipynb` | 8 / 8 | 0 / 0 | yes | 8 | 0 | 0/0 | yes | pass |
| 3 | Financial Basics | `financial-basics/financial-data-statistics.ipynb` | 103 / 103 | 10 / 10 | yes | 65 | 0 | 10/10 | yes | pass |
| 4 | Financial Basics | `financial-basics/alpha-and-beta.ipynb` | 20 / 20 | 0 / 0 | yes | 14 | 0 | 0/0 | yes | pass |
| 5 | Time Series Analysis | `time-series-analysis/sma.ipynb` | 19 / 19 | 0 / 0 | yes | 14 | 0 | 0/0 | yes | pass |
| 6 | Time Series Analysis | `time-series-analysis/ewma-and-holt-winters.ipynb` | 57 / 57 | 0 / 0 | yes | 32 | 0 | 0/0 | yes | pass |
| 7 | Time Series Analysis | `time-series-analysis/arima.ipynb` | 33 / 33 | 0 / 0 | yes | 23 | 0 | 0/0 | yes | pass |
| 8 | Time Series Analysis | `time-series-analysis/stationarity.ipynb` | 33 / 33 | 0 / 0 | yes | 24 | 0 | 0/0 | yes | pass |
| 9 | Time Series Analysis | `time-series-analysis/pacf-and-acf.ipynb` | 30 / 30 | 0 / 0 | yes | 20 | 0 | 0/0 | yes | pass |
| 10 | Time Series Analysis | `time-series-analysis/arima-2.ipynb` | 28 / 28 | 0 / 0 | yes | 21 | 0 | 0/0 | yes | pass |
| 11 | Time Series Analysis | `time-series-analysis/arima-3.ipynb` | 40 / 40 | 0 / 0 | yes | 104 | 0 | 0/0 | yes | pass |
| 12 | Time Series Analysis | `time-series-analysis/acf-pacf-stock-returns.ipynb` | 19 / 19 | 0 / 0 | yes | 11 | 0 | 0/0 | yes | pass |
| 13 | Portfolio Optimization | `portfolio-optimization/2-stock-portfolio.ipynb` | 56 / 56 | 4 / 4 | yes | 33 | 0 | 4/4 | yes | pass |
| 14 | Portfolio Optimization | `portfolio-optimization/portfolio-optimization.ipynb` | 61 / 61 | 4 / 4 | yes | 4 | 0 | 4/4 | yes | pass |
| 15 | Portfolio Optimization | `portfolio-optimization/portfolio-closed-form.ipynb` | 31 / 31 | 1 / 1 | yes | 12 | 0 | 1/1 | yes | pass |
| 16 | Algorithmic Trading | `algorithmic-trading/trend-following-strategy-sma.ipynb` | 30 / 30 | 1 / 1 | yes | 19 | 0 | 1/1 | yes | pass |
| 17 | Algorithmic Trading | `algorithmic-trading/regression-based-strategy-0-1.ipynb` | 42 / 42 | 0 / 0 | yes | 27 | 0 | 0/0 | yes | pass |
| 18 | Reinforcement Learning | `reinforcement-learning/trend-following-revisited.ipynb` | 15 / 15 | 0 / 0 | yes | 3 | 0 | 0/0 | yes | pass |
| 19 | Reinforcement Learning | `reinforcement-learning/q-learning-trader.ipynb` | 16 / 16 | 0 / 0 | yes | 3 | 0 | 0/0 | yes | pass |
| 20 | Statistical Factor Models | `statistical-factor-models/pca.ipynb` | 33 / 33 | 0 / 0 | yes | 17 | 0 | 0/0 | yes | pass |
| 21 | Regime Detection and Sequence Modeling with Hidden Markov Models | `regime-detection-and-sequence-modeling-with-hidden-markov-models/hidden-markov-model.ipynb` | 20 / 20 | 0 / 0 | yes | 11 | 0 | 0/0 | yes | pass |
| 22 | Recession Prediction | `recession-prediction/recession-prediction.ipynb` | 18 / 18 | 2 / 2 | yes | 9 | 0 | 2/2 | yes | pass |
| 23 | Experiments | `experiments/ets-stocks-multiple-predictions.ipynb` | 26 / 26 | 0 / 0 | yes | 32 | 0 | 0/0 | yes | pass |

Totals: **776 code cells (776 source), 23 markdown cells (23/23 `original_html` exact), 535 output objects, 799 cells, 23 notebooks, 9 sections.** Per-section counts: Financial Basics 4, Time Series Analysis 8, Portfolio Optimization 3, Algorithmic Trading 2, Reinforcement Learning 2, Statistical Factor Models 1, Regime Detection & HMM 1, Recession Prediction 1, Experiments 1.

## Discrepancies and observations

No discrepancy was found in checks 1, 2, 4, 5, or 7, and none in the offline source-code comparison for check 3.

**D1 — Lesson count 23 vs "25" — CLOSED (user decision 2026-12-31).**
User confirmed after manual review that 23 is the complete lesson set; the spec's 25 was a miscount. Filesystem (23/23), saved authenticated index (23 ids, 9 sections), and manifest (23) agree; no fabricated lessons. No action needed.

**D2 — Cookie jar absent; live re-fetch checks 3 and 6 NOT RUN — accepted per user decision 2026-12-31.**
`/Users/nicholasdana/.hermes/cache/scratch/dl_cookies.txt` does not exist (scratch pruned 2026-12-17; no `dl_cookies*` under `~/.hermes`); unauthenticated request returns `HTTP 302 -> /signin`. Per user decision (2026-12-31, "skip live re-fetch, checks 3/6 marked NOT RUN, base verdict on offline checks"), no blocker. Residual risk: any upstream change to lesson pages after the 2026-12-11 capture is not covered; certification is against the saved HTML as source of record.

**D3 — Output `text/plain` line separators are lost in reconstructed outputs. (fidelity observation, outside checks 2/3/4; affects output rendering only, not source code)**
Source `<pre>` lines are stored as a JSON array without trailing `\n` between entries, so joining concatenates lines. Example: `notebooks/financial-basics/understanding-financial-data.ipynb`, code cell index 0, output 0:
- source: `--2022-11-01 22:23:40--  https://lazyprogrammer.me/course_files/all_stocks_5yr.csv` followed on the next line by `Resolving lazyprogrammer.me (lazyprogrammer.me)...`
- reconstructed array: line `"--2022-11-01 22:23:40--  https://lazyprogrammer.me/course_files/all_stocks_5yr.csv"` (no `\n`) followed by `"Resolving lazyprogrammer.me (lazyprogrammer.me)... 104.21.23.210, ..."`; a naive join yields `...all_stocks_5yr.csvResolving lazyprogrammer.me...`.
Output attachment is still correct per cell (counts/types aligned in check 6); this is a text-rendering fidelity defect only. Reported, not edited.

**D4 — `.gitignore` does not whitelist `notebooks/tools/`; extractor tracked only by force-add. (minor, unchanged)**
`git check-ignore -q --no-index notebooks/tools/reconstruct_ipynb.py` → ignored=true (`.gitignore:6:notebooks/*`). The file is in the index (`A`) so required tracking is met today, but a plain `git add` in a clean clone would silently skip it. Suggest adding `!notebooks/tools/`. (`notebooks/tools/validate_independent.py`, an untracked ignored validator script, is likewise ignored; it contains no cookie values.)

**D5 — `DOWNLOAD_CHECKLIST.md` is still the unfilled 8-section template. (documentation gap, unchanged)**
Placeholders `Section 1..8: <name>` vs 9 actual sections. The authoritative enumeration is the manifest / captured index (23 lessons). Filling it in would make the download spec self-standing.

**D6 — Prior run's trailing-whitespace cell observation — resolved, no defect.**
`portfolio-optimization/portfolio-closed-form.ipynb` code cell index 30 has whitespace-only source `"\n"`, identical to the saved page; its source matches exactly like every other code cell.

## Provenance spot-check detail (offline proxy; live NOT RUN)

Chosen: `financial-basics/understanding-financial-data` (early), `time-series-analysis/arima-3` (time-series), `regime-detection-and-sequence-modeling-with-hidden-markov-models/hidden-markov-model` (HMM/regime).
- Code cells: 38/38, 40/40, 20/20 exact source match in document order.
- Outputs: 29, 104, 11 respectively; per-cell output counts match on every cell; output-type sequence (stream, text/plain, text/html, image/png) matches per cell; **0 attachment mismatches** (no off-by-one). The only content difference remains D3.

## Git hygiene detail

```
git status --porcelain:
 M .gitignore
A  notebooks/DOWNLOAD_CHECKLIST.md
A  notebooks/README.md
A  notebooks/tools/reconstruct_ipynb.py
```
- `git ls-files notebooks`: exactly the 3 required docs/extractor; 0 `.ipynb`/`.html`.
- `git log --all -- '*.ipynb' '*.html'`: empty (never committed).
- `git check-ignore -q --no-index`: `.ipynb` ignored=true, `README.md` ignored=false, `DOWNLOAD_CHECKLIST.md` ignored=false, `tools/reconstruct_ipynb.py` ignored=true (see D4).

## Reproduce this run (scratch workspace, not committed)

Scripts and raw results in `/Users/nicholasdana/.hermes/kanban/workspaces/t_d431a8c9/`:
- `validate_final.py` → `validation_final.json` (checks 1, 2, 4, 5, 7, offline 3, offline 6)
- `gen_table.py` (per-notebook table), `inspect_final.py`, `summarize_final.py`
- Interpreter: `/Users/nicholasdana/.hermes/kanban/workspaces/t_d358dfb0/.venv/bin/python` (nbformat 5.11.1, bs4 4.15.0).
