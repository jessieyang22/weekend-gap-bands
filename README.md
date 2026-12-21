# weekend-gap-bands

How far do US-listed assets move while their home exchange is shut, and what price band or initial margin would have covered those moves? This is a small, reproducible study of closed-market gaps for 14 US-listed ETFs and large caps from 2015-01-02 to 2026-12-18.

## Why this matters for a 24/7 venue

[QFEX](https://qfex.com) (YC Spring 2025, New York) runs a 24/7 exchange for US equities, commodities, and FX, listing perpetual futures on traditional assets ([YC company page](https://www.ycombinator.com/companies/qfex)). When NYSE and Nasdaq are closed, a 24/7 venue is the only live price for these names, and its risk engine has to decide how wide to set price bands and initial margin without a reference market to lean on. The reopening gap (last regular-session close to the next regular-session open) is the public, measurable record of how much risk builds up during those hours.

This repo measures that gap by closure type and turns it into coverage tables a risk team could use as a starting point. It does not use any QFEX data and says nothing about QFEX's actual parameters.

## What I built

- `fetch.py` pulls daily bars (open, close, and dividend and split adjusted close) from Yahoo's public chart endpoint into `data/`, which is gitignored.
- `gapbands.py` classifies every close-to-open gap as a weeknight (1 calendar day), a regular weekend (Friday to Monday), or a long closure (holiday weekends and mid-week holidays). It computes the 95th, 99th, and 99.9th percentile absolute gap, the share of total variance that arrives while the exchange is closed, and the share of weekend and holiday reopenings that land inside a band of plus or minus 1, 2, 5, and 10 percent.
- `run.py` writes `results/by_asset.json`, `results/bands.csv`, and `results/summary.json`.
- `check_readme.py` fails if any headline number below differs from `results/summary.json`.

## Results

Closed-market moves are a big part of total risk. For SPY, 42.7 percent of squared daily log return arrived between the close and the next open. For gold (GLD) it was 61.4 percent and for the euro (FXE) 63.3 percent, since the underlying keeps trading abroad while the US listing is shut.

Weekend gaps are only a little bigger than weeknight gaps. A regular weekend keeps the market shut for about 65.5 hours versus 17.5 hours on a weeknight. If gap size grew with the square root of time, weekend gaps would be about 1.93 times weeknight gaps. The actual ratio of mean absolute gaps was 1.2 for SPY and 1.12 on average across all 14 assets, and 14 of 14 assets were below 2. Hours closed are a weak guide to weekend margin. News flow matters more than the clock.

Earnings nights can outweigh weekends for single names. For AMZN, JPM, and META the 99th percentile weeknight gap was larger than the 99th percentile weekend gap, since US companies mostly report after the close on weekdays.

Band coverage for weekend reopenings varies a lot by asset. SPY's 99th percentile weekend gap was 3.92 percent and its 99.9th percentile was 8.83 percent, and a plus or minus 2 percent band held 97.7 percent of SPY weekend and holiday reopenings across 541 regular weekends. The median single stock in the set had a 99th percentile weekend gap of 5.39 percent. The widest was TSLA at 10.37 percent and the narrowest was FXE at 1.07 percent.

Full per-asset table is in `results/bands.csv`. Columns ending in `_cover` are the percent of weekend and holiday reopenings inside that band.

### Headline numbers (checked by `check_readme.py`)

| key | value |
|---|---|
| assets | 14 |
| spy_weekends | 541 |
| spy_closed_variance_share_pct | 42.7 |
| gld_closed_variance_share_pct | 61.4 |
| fxe_closed_variance_share_pct | 63.3 |
| spy_weekend_p99_pct | 3.92 |
| spy_weekend_p99_9_pct | 8.83 |
| spy_weekend_to_weeknight_ratio | 1.2 |
| mean_weekend_to_weeknight_ratio | 1.12 |
| sqrt_time_ratio | 1.93 |
| assets_ratio_below_2 | 14 |
| spy_band2_cover_pct | 97.7 |
| median_stock_weekend_p99_pct | 5.39 |
| widest_weekend_p99 | TSLA 10.37 |
| narrowest_weekend_p99 | FXE 1.07 |
| stocks_weeknight_p99_above_weekend | AMZN JPM META |

## How to run

```
python3 -m venv .venv && .venv/bin/pip install pytest
.venv/bin/python fetch.py        # needs network, writes data/
.venv/bin/python run.py          # writes results/
.venv/bin/python -m pytest -q && .venv/bin/python check_readme.py
```

No third-party packages are needed for the analysis itself, only the Python standard library.

## Limits

- Daily bars only. The study sees the regular-session open, not the first pre-market print, so it measures the full gap a 24/7 venue would have to absorb before the reference market reopens, not the path inside the closure.
- ETFs stand in for the underlying markets. USO, GLD, and FXE are proxies for oil, gold, and euro futures and spot, which trade on their own schedules.
- 14 assets and about 12 years. March 2020 sets most of the tail numbers, so the 99.9th percentile rests on very few weekends.
- Percentiles are of the absolute simple return between the adjusted close and the adjusted next open, so ex-dividend drops are not counted as gaps.
- Raw prices are not committed because Yahoo data is not licensed for redistribution. Only derived statistics are in `results/`. Rerun `fetch.py` to rebuild them.
- This is a descriptive study of public prices. It is not a trading signal and it is not a statement about any venue's real risk settings.

## License

MIT for the code. See `LICENSE`.
