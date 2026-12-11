"""
engine.py - runs the full pipeline for one uploaded file:

    read file -> preprocess (clean + validate) -> department analysis (ML) -> JSON result

It does not depend on Django, so it can be tested on its own:
    python -m core.analytics.engine hr sample_data/hr_employees.csv

history() re-runs the same analysis on the data "as it was" at the end of earlier months
(backtesting). This produces a genuine risk trend over time from a single upload.
"""

import sys

import pandas as pd

from . import finance, hr, inventory, sales
from .common import to_json_safe
from .preprocess import clean, read_file

ANALYZERS = {"hr": hr.analyze, "finance": finance.analyze, "sales": sales.analyze, "inventory": inventory.analyze}
DATE_COLUMN = {"finance": "Date", "sales": "Order Date", "inventory": "Month"}   # HR data has no dates


def run(path: str, dept: str, with_artifacts: bool = False):
    raw = read_file(path)
    df, report = clean(raw, dept)
    result = ANALYZERS[dept](df)
    export = result.pop("export")
    artifacts = result.pop("artifacts", None)
    out = (to_json_safe(result), to_json_safe(report), export)
    return out + (artifacts,) if with_artifacts else out


def history(path: str, dept: str, points: int = 6):
    """{"points": [(as_of_date, risk_dict), ...] for the `points` month-ends before the latest month,
        "end": last month-end covered by the data}. HR data has no dates, so it has no history."""
    if dept not in DATE_COLUMN:
        return {"points": [], "end": None}
    df, _ = clean(read_file(path), dept)
    col = DATE_COLUMN[dept]
    last = df[col].max().to_period("M")
    out = []
    for k in range(points, 0, -1):
        as_of = (last - k).to_timestamp(how="end").normalize()
        part = df[df[col] <= as_of]
        try:
            res = ANALYZERS[dept](part.copy())
        except Exception:      # not enough history that far back - skip that point
            continue
        out.append((as_of.date(), to_json_safe(res["risk"])))
    return {"points": out, "end": last.to_timestamp(how="end").normalize().date()}


if __name__ == "__main__":
    import json
    res, rep, exp = run(sys.argv[2], sys.argv[1])
    print(json.dumps(rep, indent=1))
    print(json.dumps({k: res[k] for k in ("risk", "kpis", "insights", "model")}, indent=1, ensure_ascii=False))
    print("alerts:", [(a["level"], a["title"]) for a in res["alerts"]])
