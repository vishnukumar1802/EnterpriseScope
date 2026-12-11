"""
cross.py - CROSS-DEPARTMENT INSIGHTS: connects the results of different departments.

  1. Correlation  : do monthly expenses, revenue and inventory demand move together?
  2. Growth gap   : are expenses growing faster than revenue (margin pressure)?
  3. Hotspots     : is the same business department flagged by more than one module?
                    (e.g. "Sales" has high attrition in HR AND is over budget in Finance)
Works only on results already computed, so it needs no extra model training.
"""

import pandas as pd

ALIASES = {"human resources": "HR", "hr": "HR", "research & development": "R&D", "r&d": "R&D"}


def _norm(name: str) -> str:
    return ALIASES.get(str(name).strip().lower(), str(name).strip())


def _series(data_by_dept: dict) -> dict:
    out = {}
    fin = data_by_dept.get("finance")
    if fin and fin.get("charts", {}).get("forecast"):
        fc = fin["charts"]["forecast"]; out["Expenses"] = pd.Series(fc["actual"], index=fc["labels"])
    sal = data_by_dept.get("sales")
    if sal and sal.get("charts", {}).get("forecast"):
        fc = sal["charts"]["forecast"]; out["Revenue"] = pd.Series(fc["actual"], index=fc["labels"])
    inv = data_by_dept.get("inventory")
    if inv and inv.get("charts", {}).get("demand"):
        d = inv["charts"]["demand"]; out["Inventory demand"] = pd.Series(d["actual"], index=d["labels"])
    return out


def _growth(s: pd.Series, n=6):
    if len(s) < 2 * n:
        return None
    recent, before = s.iloc[-n:].sum(), s.iloc[-2 * n:-n].sum()
    return (recent - before) / before if before else None


def analyse(data_by_dept: dict) -> dict:
    series = _series(data_by_dept)
    insights, corr_out, index_chart = [], None, None

    if len(series) >= 2:
        frame = pd.DataFrame(series).dropna()           # keep months present in every series
        if len(frame) >= 6:
            corr = frame.corr().round(2)
            short = {"Inventory demand": "Demand"}
            corr_out = {"labels": [short.get(c, c) for c in corr.columns], "matrix": corr.values.tolist(), "months": len(frame)}
            cols = list(corr.columns)
            for i in range(len(cols)):
                for j in range(i + 1, len(cols)):
                    r = corr.iloc[i, j]
                    if abs(r) >= 0.6:
                        how = "rise and fall together" if r > 0 else "move in opposite directions"
                        insights.append(f"{cols[i]} and {cols[j].lower()} {how} (correlation r = {r:+.2f} over {len(frame)} months).")
            index_chart = {"labels": list(frame.index),
                           "series": {c: (frame[c] / frame[c].iloc[0] * 100).round(1).tolist() for c in cols}}

    if "Expenses" in series and "Revenue" in series:
        ge, gr = _growth(series["Expenses"]), _growth(series["Revenue"])
        if ge is not None and gr is not None:
            if ge > gr + 0.02:
                insights.append(f"Margin pressure: expenses grew {ge * 100:.1f}% in the last 6 months while revenue grew only {gr * 100:.1f}%.")
            else:
                insights.append(f"Healthy growth: revenue grew {gr * 100:.1f}% in the last 6 months against {ge * 100:.1f}% growth in expenses.")

    # ---- hotspots: the same business department flagged by more than one module
    flagged = {}
    hr = data_by_dept.get("hr")
    if hr:
        overall = None
        p = hr.get("charts", {}).get("patterns", {}).get("department")
        if p:
            rates = dict(zip(p["labels"], p["rates"])); overall = sum(rates.values()) / max(len(rates), 1)
            for d, r in rates.items():
                if r > overall * 1.15:
                    flagged.setdefault(_norm(d), []).append(f"HR: attrition {r}%")
    fin = data_by_dept.get("finance")
    if fin:
        for row in fin.get("budget_table", []):
            if row.get("level") in ("High", "Medium"):
                flagged.setdefault(_norm(row["department"]), []).append(f"Finance: {row.get('usage')}% of budget")
    sal = data_by_dept.get("sales")
    if sal and any(a.get("level") == "High" for a in sal.get("alerts", [])):
        flagged.setdefault("Sales", []).append("Sales: declining products/regions")
    hotspots = [{"department": d, "signals": s} for d, s in flagged.items() if len(s) >= 2]
    for h in hotspots:
        insights.insert(0, f"Hotspot: the {h['department']} department is flagged by {len(h['signals'])} modules ({'; '.join(h['signals'])}).")

    return {"insights": insights, "correlation": corr_out, "index_chart": index_chart, "hotspots": hotspots}
