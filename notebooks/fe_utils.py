"""Shared helpers for the course notebooks.

Import from any notebook (they live one folder down, in ``notebooks/NN-*/``)::

    import sys; sys.path.append('..')
    from fe_utils import read_prices

The price CSVs in the repo (``sp500full.csv``, ``sp500sub.csv``, ``data/*.csv``)
are written by recent ``yfinance`` versions, which add two extra header rows
(``Ticker`` and ``Date``) and use ``Price`` as the name of the date column.
``format_df`` undoes all of that in one shot.
"""
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent          # repo root
EXTERNAL = ROOT / "data" / "external"                    # downloaded course files
COURSE_FILES = "https://lazyprogrammer.me/course_files"

_OHLCV = ["Date", "Open", "High", "Low", "Close", "Volume"]


def format_df(df, date_index=False, lowercase=True, decimals=2):
    """Return a cleaned copy of a raw price DataFrame.

    Handles the raw yfinance CSV layout (``Price`` column, ``Ticker`` / ``Date``
    junk rows) as well as already-clean frames, and produces::

        date        open   high    low  close   volume  Name
        2013-02-08  15.07  15.12  14.63  14.75  8407500  AAL

    * ``date`` is ``datetime64`` (column by default, index if ``date_index``).
    * open/high/low/close are floats rounded to ``decimals`` (None = no rounding),
      volume is ``int64``. Any other columns (e.g. ``Name``, ``Adj Close``) are
      kept, after the OHLCV columns.
    * ``lowercase=False`` keeps the capitalised ``Date/Open/High/Low/Close/Volume``
      names used by the older course CSVs (``df['Close']``).
    """
    df = df.copy()

    # raw yfinance layout: date column is called "Price", followed by junk rows
    if "Price" in df.columns:
        df = df.rename(columns={"Price": "Date"})
    if "Date" not in df.columns and "date" not in df.columns:
        df = df.reset_index()                            # date was the index
    canon = {c.lower(): c for c in _OHLCV}
    df = df.rename(columns={c: canon[c.lower()] for c in df.columns
                            if isinstance(c, str) and c.lower() in canon})
    df = df[~df["Date"].isin(["Ticker", "Date"])]

    df["Date"] = pd.to_datetime(df["Date"])
    price_cols = [c for c in df.columns if c in ("Open", "High", "Low", "Close", "Adj Close")]
    for c in price_cols:
        df[c] = pd.to_numeric(df[c])
        if decimals is not None:
            df[c] = df[c].round(decimals)
    if "Volume" in df.columns:
        df["Volume"] = pd.to_numeric(df["Volume"]).astype("int64")

    first = [c for c in _OHLCV if c in df.columns]
    df = df[first + [c for c in df.columns if c not in first]]

    if lowercase:
        df = df.rename(columns={c: c.lower() for c in _OHLCV})
    date = "date" if lowercase else "Date"
    df = df.set_index(date) if date_index else df.reset_index(drop=True)
    return df


def read_prices(filename, **format_kwargs):
    """``pd.read_csv`` a price file (path relative to the repo root) + ``format_df``."""
    return format_df(pd.read_csv(ROOT / filename), **format_kwargs)


def read_close(filename="sp500full.csv"):
    """Wide table of close prices: one column per ticker, indexed by Date."""
    df = read_prices(filename, date_index=False, lowercase=False)
    return df.pivot(index="Date", columns="Name", values="Close")


def download(filename):
    """Fetch a course data file into ``data/external/`` (once) and return its path."""
    path = EXTERNAL / filename
    if not path.exists():
        EXTERNAL.mkdir(parents=True, exist_ok=True)
        req = Request(f"{COURSE_FILES}/{filename}", headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(req, timeout=60) as r:
            path.write_bytes(r.read())
    return path
