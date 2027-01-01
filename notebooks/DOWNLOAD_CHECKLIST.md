# Notebook Download Checklist

**Status: COMPLETE.** All 23 notebooks across 9 sections were downloaded
from the authenticated session below and reconstructed into `.ipynb` files
(see `manifest.json` for per-notebook counts and `VALIDATION.md` for the
independent validation report). Live re-fetch checks were skipped by user
decision on 2026-12-31 because the session cookie jar was pruned.

Source URL:

https://deeplearningcourses.com/notebooks/RUGTbcJhubRYEa0h14NeFQ

Saved into this `notebooks/` directory: `.ipynb` files under
`notebooks/NN-<section>/` and the raw `.html` pages under
`notebooks/_html_nbs/NN-<section>/`. Both are committed to this fork (see
`README.md`).

## Per-section checklist

- [x] Section 1: Financial Basics — 4 notebooks: Understanding Financial
  Data, Adjusted Close, Financial Data Statistics, Alpha and Beta
- [x] Section 2: Time Series Analysis — 8 notebooks: SMA, EWMA and
  Holt-Winters, ARIMA, Stationarity, PACF and ACF, ARIMA 2, ARIMA 3,
  ACF/PACF Stock Returns
- [x] Section 3: Portfolio Optimization — 3 notebooks: 2 Stock Portfolio,
  Portfolio Optimization, Portfolio Closed-Form
- [x] Section 4: Algorithmic Trading — 2 notebooks: Trend Following
  Strategy SMA, Regression-Based Strategy 0-1
- [x] Section 5: Reinforcement Learning — 2 notebooks: Trend-Following
  Revisited, Q-Learning Trader
- [x] Section 6: Statistical Factor Models — 1 notebook: PCA
- [x] Section 7: Regime Detection and Sequence Modeling with Hidden Markov
  Models — 1 notebook: Hidden Markov Model
- [x] Section 8: Recession Prediction — 1 notebook: Recession Prediction
- [x] Section 9: Experiments — 1 notebook: ETS Stocks Multiple Predictions

**Total: 23 notebooks, 9 sections** (the original "25" in early task
specs was a miscount; the source index contains 23 lessons).

## Offline rebuild

To rebuild the `.ipynb` files from the saved `.html` archives without
network access or a cookie jar:

```sh
python notebooks/tools/reconstruct_ipynb.py \
    --rebuild-from-html --out-dir notebooks
```

This reads `manifest.json`, verifies cell counts, preserves existing
`retrieved_at` metadata, and validates each notebook before writing.

## Notes

- The page requires an authenticated login; unauthenticated fetches
  redirect to `/signin` and are refused.
- Never commit the session cookie jar.
- This fork may be stale relative to upstream; check for updates.
