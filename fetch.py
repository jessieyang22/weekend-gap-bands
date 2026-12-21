"""Download daily OHLC bars from Yahoo's public chart endpoint into data/ (gitignored).

Raw prices are not committed because Yahoo data is not licensed for redistribution.
Run: python fetch.py
"""
import csv
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone

from gapbands import ASSETS, START, END

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
URL = ("https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
       "?period1={p1}&period2={p2}&interval=1d&events=div%2Csplit")


def to_epoch(day):
    return int(datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())


def fetch(sym):
    url = URL.format(sym=sym, p1=to_epoch(START), p2=to_epoch(END) + 86400)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research script)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    res = payload["chart"]["result"][0]
    tz = res["meta"]["exchangeTimezoneName"]
    q = res["indicators"]["quote"][0]
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    rows = []
    offset = res["meta"]["gmtoffset"]
    for i, ts in enumerate(res["timestamp"]):
        o, c = q["open"][i], q["close"][i]
        if o is None or c is None or o <= 0 or c <= 0:
            continue
        day = datetime.fromtimestamp(ts + offset, tz=timezone.utc).strftime("%Y-%m-%d")
        a = adj[i] if adj[i] else c
        rows.append((day, o, q["high"][i], q["low"][i], c, a))
    return tz, rows


def main():
    os.makedirs(DATA, exist_ok=True)
    for sym in ASSETS:
        tz, rows = fetch(sym)
        with open(os.path.join(DATA, f"{sym}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "open", "high", "low", "close", "adjclose"])
            w.writerows(rows)
        print(f"{sym}: {len(rows)} bars ({rows[0][0]} to {rows[-1][0]}), tz {tz}")
        time.sleep(1.5)


if __name__ == "__main__":
    sys.exit(main())
