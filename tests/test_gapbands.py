import math
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gapbands import analyze, band_cover, classify, pct, quantile  # noqa: E402


def test_classify():
    assert classify(date(2026, 12, 14), date(2026, 12, 15)) == "weeknight"  # Mon -> Tue
    assert classify(date(2026, 12, 11), date(2026, 12, 14)) == "weekend"  # Fri -> Mon
    assert classify(date(2026, 11, 26), date(2026, 11, 27)) == "weeknight"
    assert classify(date(2026, 1, 16), date(2026, 1, 20)) == "long_closure"  # MLK weekend
    assert classify(date(2026, 12, 24), date(2026, 12, 28)) == "long_closure"  # Christmas


def test_quantile_matches_numpy_linear():
    xs = [1, 2, 3, 4, 5]
    assert quantile(xs, 0.5) == 3
    assert math.isclose(quantile(xs, 0.99), 4.96)
    assert quantile([7], 0.999) == 7


def test_pct_is_symmetric_simple_move():
    assert math.isclose(pct(math.log(1.02)), 2.0)
    assert math.isclose(pct(math.log(0.98)), 2.0)  # a 2% drop is a 2% move


def _rows():
    # Thu, Fri, Mon, Tue with a 5% weekend gap and a 1% weeknight gap
    return [
        (date(2026, 12, 10), 100.0, 100.0),
        (date(2026, 12, 11), 101.0, 100.0),
        (date(2026, 12, 14), 105.0, 105.0),
        (date(2026, 12, 15), 106.05, 106.05),
    ]


def test_analyze_buckets_and_variance_share():
    r = analyze(_rows())
    assert r["weekend"]["n"] == 1 and r["weeknight"]["n"] == 2
    assert math.isclose(r["weekend"]["max_pct"], 5.0, abs_tol=0.01)
    # all intraday returns are zero except Fri (101 -> 100)
    closed = math.log(1.01) ** 2 + math.log(1.05) ** 2 + math.log(1.01) ** 2
    intraday = math.log(100 / 101) ** 2
    assert math.isclose(r["closed_variance_share_pct"], round(100 * closed / (closed + intraday), 1))


def test_band_cover():
    rows = _rows()
    assert band_cover(rows, 2) == 0.0
    assert band_cover(rows, 5.01) == 100.0
