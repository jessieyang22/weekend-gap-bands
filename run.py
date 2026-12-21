"""Compute closed-market gap stats from data/ and write results/.

Run: python run.py
"""
import csv
import json
import os

from gapbands import ASSETS, run

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    res = run(os.path.join(HERE, "data"))
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)

    # headline numbers the README quotes, all derived here
    stock_syms = ["AAPL", "MSFT", "NVDA", "AMZN", "TSLA", "META", "JPM", "XOM"]
    summary = {
        "assets": len(ASSETS),
        "window": f"{res['SPY']['first']} to {res['SPY']['last']}",
        "spy_weekends": res["SPY"]["weekend"]["n"],
        "spy_closed_variance_share_pct": res["SPY"]["closed_variance_share_pct"],
        "spy_weekend_p99_pct": res["SPY"]["weekend"]["p99_pct"],
        "spy_weekend_p99_9_pct": res["SPY"]["weekend"]["p99.9_pct"],
        "spy_weekend_to_weeknight_ratio": res["SPY"]["weekend_to_weeknight_mean_ratio"],
        "spy_band2_cover_pct": res["SPY"]["weekend_band_cover_pct"]["2"],
        "median_stock_weekend_p99_pct": sorted(res[s]["weekend"]["p99_pct"] for s in stock_syms)[len(stock_syms) // 2 - 1:len(stock_syms) // 2 + 1],
        "widest_weekend_p99": max(((res[s]["weekend"]["p99_pct"], s) for s in ASSETS))[::-1],
        "narrowest_weekend_p99": min(((res[s]["weekend"]["p99_pct"], s) for s in ASSETS))[::-1],
        "mean_weekend_to_weeknight_ratio": round(
            sum(res[s]["weekend_to_weeknight_mean_ratio"] for s in ASSETS) / len(ASSETS), 2),
        "assets_ratio_below_2": sum(res[s]["weekend_to_weeknight_mean_ratio"] < 2 for s in ASSETS),
        # if gap size grew with the square root of hours closed: Fri 4pm to Mon 9:30am
        # is 65.5 hours, a weeknight 4pm to 9:30am is 17.5 hours
        "sqrt_time_ratio": round((65.5 / 17.5) ** 0.5, 2),
        "stocks_weeknight_p99_above_weekend": sorted(
            s for s in stock_syms if res[s]["weeknight"]["p99_pct"] > res[s]["weekend"]["p99_pct"]),
        "gld_closed_variance_share_pct": res["GLD"]["closed_variance_share_pct"],
        "fxe_closed_variance_share_pct": res["FXE"]["closed_variance_share_pct"],
    }
    lo, hi = summary["median_stock_weekend_p99_pct"]
    summary["median_stock_weekend_p99_pct"] = round((lo + hi) / 2, 2)

    with open(os.path.join(HERE, "results", "by_asset.json"), "w") as f:
        json.dump(res, f, indent=2)
    with open(os.path.join(HERE, "results", "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    cols = ["symbol", "name", "closed_variance_share_pct",
            "weeknight_p99_pct", "weekend_p95_pct", "weekend_p99_pct", "weekend_p99.9_pct",
            "weekend_max_pct", "long_closure_p99_pct", "weekend_to_weeknight_mean_ratio",
            "band1_cover", "band2_cover", "band5_cover", "band10_cover"]
    with open(os.path.join(HERE, "results", "bands.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for s, r in res.items():
            c = r["weekend_band_cover_pct"]
            w.writerow([s, r["name"], r["closed_variance_share_pct"],
                        r["weeknight"]["p99_pct"], r["weekend"]["p95_pct"], r["weekend"]["p99_pct"],
                        r["weekend"]["p99.9_pct"], r["weekend"]["max_pct"], r["long_closure"]["p99_pct"],
                        r["weekend_to_weeknight_mean_ratio"], c["1"], c["2"], c["5"], c["10"]])
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
