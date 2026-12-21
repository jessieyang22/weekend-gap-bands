"""Closed-market gap statistics for US-listed reference assets.

For a venue that quotes US assets 24/7, the hardest risk period is when the
reference exchange is shut. This module measures how far the next regular-session
open lands from the last close, split by how long the market was closed, and turns
that into the price band or initial margin that would have covered a given share
of closures.
"""
import csv
import math
import os
from datetime import date

START = "2015-01-01"
END = "2026-12-18"

ASSETS = {
    "SPY": "S&P 500 ETF",
    "QQQ": "Nasdaq-100 ETF",
    "IWM": "Russell 2000 ETF",
    "GLD": "Gold ETF",
    "USO": "Oil ETF",
    "FXE": "Euro ETF",
    "AAPL": "Apple",
    "MSFT": "Microsoft",
    "NVDA": "Nvidia",
    "AMZN": "Amazon",
    "TSLA": "Tesla",
    "META": "Meta",
    "JPM": "JPMorgan",
    "XOM": "Exxon",
}

QUANTILES = (0.95, 0.99, 0.999)


def load(path):
    rows = []
    with open(path) as f:
        for r in csv.DictReader(f):
            # scale open and close by the dividend+split factor so ex-dividend
            # drops are not counted as closed-market gaps
            close = float(r["close"])
            f = float(r.get("adjclose") or close) / close
            rows.append((date.fromisoformat(r["date"]), float(r["open"]) * f, close * f))
    rows.sort()
    return rows


def classify(prev_day, day):
    """Bucket a closure by calendar days between sessions."""
    gap_days = (day - prev_day).days
    if gap_days == 1:
        return "weeknight"
    if gap_days == 3 and prev_day.weekday() == 4:
        return "weekend"
    return "long_closure"  # holiday weekends and mid-week holidays


def gaps(rows):
    """Yield (bucket, closed_log_return, open_to_close_log_return, day)."""
    for (d0, _o0, c0), (d1, o1, c1) in zip(rows, rows[1:]):
        yield classify(d0, d1), math.log(o1 / c0), math.log(c1 / o1), d1


def quantile(xs, q):
    """Linear-interpolated quantile, same as numpy's default."""
    s = sorted(xs)
    if not s:
        return float("nan")
    pos = (len(s) - 1) * q
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def pct(x):
    """Signed log move to an absolute simple move in percent."""
    return abs(math.expm1(x)) * 100


def analyze(rows):
    by = {"weeknight": [], "weekend": [], "long_closure": []}
    closed_var = open_var = 0.0
    for bucket, closed, intraday, _d in gaps(rows):
        by[bucket].append(closed)
        closed_var += closed * closed
        open_var += intraday * intraday
    out = {"n_sessions": len(rows), "first": rows[0][0].isoformat(), "last": rows[-1][0].isoformat()}
    # share of total squared log return that arrives while the exchange is shut
    out["closed_variance_share_pct"] = round(100 * closed_var / (closed_var + open_var), 1)
    for bucket, xs in by.items():
        absx = [pct(x) for x in xs]
        b = {"n": len(xs)}
        for q in QUANTILES:
            b[f"p{q * 100:g}_pct"] = round(quantile(absx, q), 2)
        b["max_pct"] = round(max(absx), 2) if absx else None
        b["mean_abs_pct"] = round(sum(absx) / len(absx), 3) if absx else None
        out[bucket] = b
    # weekend vs weeknight typical size: is a 64 hour closure worse than a 16 hour one?
    out["weekend_to_weeknight_mean_ratio"] = round(
        out["weekend"]["mean_abs_pct"] / out["weeknight"]["mean_abs_pct"], 2)
    return out


def band_cover(rows, band_pct, buckets=("weekend", "long_closure")):
    """Share of closures (in buckets) whose reopening gap stayed inside +/- band_pct."""
    xs = [pct(c) for b, c, _i, _d in gaps(rows) if b in buckets]
    return 100 * sum(x <= band_pct for x in xs) / len(xs)


def worst_weekends(rows, k=3):
    xs = [(pct(c), d, 1 if c > 0 else -1) for b, c, _i, d in gaps(rows) if b in ("weekend", "long_closure")]
    xs.sort(reverse=True)
    return [{"reopen_day": d.isoformat(), "gap_pct": round(g * s, 2)} for g, d, s in xs[:k]]


def run(data_dir):
    results = {}
    for sym in ASSETS:
        path = os.path.join(data_dir, f"{sym}.csv")
        rows = load(path)
        r = analyze(rows)
        r["name"] = ASSETS[sym]
        r["weekend_band_cover_pct"] = {
            str(b): round(band_cover(rows, b), 1) for b in (1, 2, 5, 10)}
        r["worst_closures"] = worst_weekends(rows)
        results[sym] = r
    return results
