"""Fail (exit 1) if any headline number in README.md differs from results/summary.json.

Checks two things. Every row of the README's headline table must equal the
matching summary value, and every summary value must also appear in the README prose.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def fmt(v):
    if isinstance(v, list):
        return " ".join(str(x) for x in v)
    return str(v)


def main():
    summary = json.load(open(os.path.join(HERE, "results", "summary.json")))
    readme = open(os.path.join(HERE, "README.md")).read()
    table = dict(re.findall(r"^\| (\w+) \| ([^|]+?) \|$", readme, flags=re.M))
    table.pop("key", None)
    prose = readme.split("### Headline numbers")[0]
    errors = []
    for k, v in table.items():
        if k not in summary:
            errors.append(f"README key {k} not in summary.json")
        elif fmt(summary[k]) != v:
            errors.append(f"{k}: README {v} vs results {fmt(summary[k])}")
    for k, v in summary.items():
        if k == "window":
            continue
        if k not in table:
            errors.append(f"summary key {k} missing from README table")
        parts = v if isinstance(v, list) else [v]
        for p in parts:
            if not re.search(r"(?<![\d.])" + re.escape(str(p)) + r"(?![\d])", prose):
                errors.append(f"{k}: value {p} not found in README prose")
    if summary["window"].replace(" to ", " to ") not in prose:
        errors.append("window dates not in README prose")
    for e in errors:
        print("FAIL", e)
    print(f"checked {len(table)} table rows and {len(summary)} summary values, {len(errors)} mismatches")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
