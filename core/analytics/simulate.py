"""
simulate.py - WHAT-IF SIMULATOR (prescriptive analytics) for HR.

Re-uses the trained attrition model saved after analysis to answer:
  * Employee what-if : "If this employee stops overtime and gets a 10% hike, how does their risk change?"
  * Policy what-if   : "If we cut overtime for 30% of overtime workers and promote everyone overdue,
                        how many fewer employees are expected to leave?"
No retraining happens: the same model simply scores the changed data.
"""

import math

import numpy as np
import pandas as pd

from .explain import explain_rows

EDITABLE = ["OverTime", "BusinessTravel", "JobSatisfaction", "EnvironmentSatisfaction", "WorkLifeBalance",
            "MonthlyIncome", "PercentSalaryHike", "YearsSinceLastPromotion", "DistanceFromHome"]


def _level(p):
    return "High" if p >= 0.6 else "Medium" if p >= 0.35 else "Low"


def editable_fields(bundle):
    """Which inputs the simulator can change for this dataset, with allowed values / ranges."""
    fields = []
    for f in EDITABLE:
        if f in bundle["cats"]:
            fields.append({"key": f, "type": "select", "options": bundle["options"][f]})
        elif f in bundle["nums"]:
            lo, hi = bundle["ranges"][f]
            fields.append({"key": f, "type": "number", "min": lo, "max": hi})
    return fields


def _find(bundle, emp_id):
    cur = bundle["current"]
    hit = cur[cur["EmployeeNumber"].astype(str) == str(emp_id)]
    if hit.empty:
        raise KeyError(emp_id)
    return hit.iloc[[0]].copy()


def employee(bundle, emp_id):
    row = _find(bundle, emp_id)
    why = explain_rows(bundle["model"], row, bundle["background"], bundle["nums"], bundle["cats"])[0]
    values = {f["key"]: (row.iloc[0][f["key"]] if f["type"] == "select" else float(row.iloc[0][f["key"]]))
              for f in editable_fields(bundle)}
    return {"id": str(emp_id), "values": values, "department": str(row.iloc[0].get("Department", "-")),
            "prob": why["prob"], "level": _level(why["prob"] / 100), "why": why}


def employee_whatif(bundle, emp_id, changes):
    before = employee(bundle, emp_id)
    row = _find(bundle, emp_id)
    for f in editable_fields(bundle):
        k = f["key"]
        if k not in changes:
            continue
        if f["type"] == "select":
            if str(changes[k]) in f["options"]:
                row[k] = str(changes[k])
        else:
            row[k] = float(np.clip(float(changes[k]), f["min"], f["max"]))
    why = explain_rows(bundle["model"], row, bundle["background"], bundle["nums"], bundle["cats"])[0]
    return {"before": {"prob": before["prob"], "level": before["level"]},
            "after": {"prob": why["prob"], "level": _level(why["prob"] / 100)},
            "change": round(why["prob"] - before["prob"], 1), "why": why}


def policy(bundle, overtime_cut_pct=0, extra_hike_pct=0, satisfaction_boost=0, promote_overdue=False):
    """Apply an HR policy to every current employee and compare expected attrition before and after."""
    model, feats = bundle["model"], bundle["nums"] + bundle["cats"]
    cur = bundle["current"].copy()
    before = model.predict_proba(cur[feats])[:, 1]
    sim = cur.copy()
    actions = []

    if overtime_cut_pct and "OverTime" in sim.columns:
        ot = sim.index[sim["OverTime"].astype(str).str.lower() == "yes"]
        n = math.ceil(len(ot) * min(max(overtime_cut_pct, 0), 100) / 100)
        chosen = pd.Series(before, index=sim.index).loc[ot].sort_values(ascending=False).index[:n]  # highest risk first
        sim.loc[chosen, "OverTime"] = "No"
        actions.append(f"Removed overtime for {n} of {len(ot)} overtime workers (highest-risk first)")
    if extra_hike_pct and "PercentSalaryHike" in sim.columns:
        sim["PercentSalaryHike"] = sim["PercentSalaryHike"] + extra_hike_pct
        if "MonthlyIncome" in sim.columns:
            sim["MonthlyIncome"] = sim["MonthlyIncome"] * (1 + extra_hike_pct / 100)
        actions.append(f"Gave everyone an extra {extra_hike_pct}% salary hike")
    if satisfaction_boost and "JobSatisfaction" in sim.columns:
        sim["JobSatisfaction"] = (sim["JobSatisfaction"] + satisfaction_boost).clip(upper=4)
        actions.append(f"Raised job satisfaction by {satisfaction_boost} level(s) (e.g. through engagement programmes)")
    if promote_overdue and "YearsSinceLastPromotion" in sim.columns:
        overdue = sim["YearsSinceLastPromotion"] >= 5
        sim.loc[overdue, "YearsSinceLastPromotion"] = 0
        actions.append(f"Promoted {int(overdue.sum())} employees waiting 5+ years")

    after = model.predict_proba(sim[feats])[:, 1]
    lvl_b = np.array([_level(p) for p in before]); lvl_a = np.array([_level(p) for p in after])
    by_dept = []
    if "Department" in cur.columns:
        for d, idx in cur.groupby("Department").groups.items():
            b, a = before[cur.index.get_indexer(idx)], after[cur.index.get_indexer(idx)]
            by_dept.append({"department": str(d), "employees": len(idx), "before": round(float(b.sum()), 1),
                            "after": round(float(a.sum()), 1), "saved": round(float(b.sum() - a.sum()), 1)})
    return {
        "employees": len(cur), "actions": actions or ["No changes selected"],
        "before": {"expected_leavers": round(float(before.sum()), 1), "high": int((lvl_b == "High").sum()),
                   "avg_risk": round(float(before.mean()) * 100, 1)},
        "after": {"expected_leavers": round(float(after.sum()), 1), "high": int((lvl_a == "High").sum()),
                  "avg_risk": round(float(after.mean()) * 100, 1)},
        "saved": round(float(before.sum() - after.sum()), 1),
        "by_department": sorted(by_dept, key=lambda r: -r["saved"]),
    }
