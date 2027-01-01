Financial Engineering and Artificial Intelligence in Python
===========================================================

Link to the course:

https://deeplearningcourses.com/c/ai-finance

Most of the course is done using Google Colab. This repository contains supplementary files such as data downloaders and references.

This fork also keeps a local copy of the course notebooks in [`notebooks/`](notebooks/README.md), edited to run on your own machine.


Running the notebooks locally
=============================

1. Create an environment and install the dependencies:

   ```sh
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Get the price data. `data/`, `sp500full.csv` and `sp500sub.csv` are not committed, so generate them once (about 400 tickers, 2010-2018, from Yahoo Finance via `yfinance`):

   ```sh
   python get_data.py         # writes data/<TICKER>.csv
   python append.py           # writes sp500full.csv (all tickers)
   python append_small.py     # writes sp500sub.csv (random sample plus a fixed core set)
   ```

3. Open a notebook in VS Code or Jupyter with the `.venv` interpreter selected. Run it with its own folder as the working directory (the default), because notebooks import the shared helpers from `notebooks/fe_utils.py`.

`notebooks/fe_utils.py` cleans the raw `yfinance` CSVs (`format_df`, `read_prices`, `read_close`) and downloads the few course files that are not produced by the scripts above (`download`) into `data/external/`.



Why you should not fork this repo
=================================

I've noticed that many people have out-of-date forks. Thus, I recommend not forking this repository if you take one of my courses. I am constantly updating my courses, and your fork will soon become out-of-date. You should clone the repository instead to make it easy to get updates (i.e. just "git pull" randomly and frequently).