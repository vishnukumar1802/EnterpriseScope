"""
finance.py - FINANCE ANALYSIS: unusual expenses + future expenditure + budget overruns.

  Anomaly detection : Isolation Forest on [log amount, how far the amount is from the usual amount
                      for that category (robust z-score)] -> flags unusual transactions
  Prediction        : monthly expenditure forecast (Linear Regression with trend + seasonality)
                      and next-month spend per department vs its budget -> budget overrun risk
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression

from .common import forecast_monthly, inr, num, pct, risk_summary


def _dept_next_month(monthly: pd.Series) -> float:
    """Trend of the last 6 months for one department, projected one month ahead."""
    recent = monthly.tail(6)
    if len(recent) < 3:
        return float(recent.iloc[-1])
    t = np.arange(len(recent)).reshape(-1, 1)
    return float(LinearRegression().fit(t, recent.to_numpy()).predict([[len(recent)]])[0])


def analyze(df: pd.DataFrame) -> dict:
    df = df.copy().sort_values("Date")
    df["month"] = df["Date"].dt.to_period("M").dt.to_timestamp()

    # ---------------- anomaly detection
    grp = df.groupby("Category")["Amount"]
    median = grp.transform("median")
    mad = grp.transform(lambda s: (s - s.median()).abs().median()).replace(0, np.nan).fillna(median * 0.1 + 1)
    df["robust_z"] = (df["Amount"] - median) / (1.4826 * mad)
    df["times_usual"] = df["Amount"] / median
    features = np.column_stack([np.log1p(df["Amount"]), df["robust_z"].clip(-10, 50)])
    iso = IsolationForest(n_estimators=300, contamination=0.02, random_state=42).fit(features)
    df["iso_flag"] = iso.predict(features) == -1
    df["anomaly"] = df["iso_flag"] & (df["robust_z"] > 3)
    df["anomaly_score"] = -iso.score_samples(features)
    anomalies = df[df["anomaly"]].sort_values("Amount", ascending=False)

    # ---------------- forecasting
    monthly = df.groupby("month")["Amount"].sum()
    fc = forecast_monthly(monthly)

    # ---------------- budget analysis per department
    # one-off unusual transactions are excluded so they don't distort the regular spending trend
    dept_monthly = df[~df["anomaly"]].groupby(["Department", "month"])["Amount"].sum().unstack(0).fillna(0)
    budgets = df.groupby("Department")["Budget"].median() if "Budget" in df.columns else None
    budget_rows, levels = [], []
    for dept in dept_monthly.columns:
        series = dept_monthly[dept]
        nxt = max(0.0, _dept_next_month(series))
        last = float(series.iloc[-1])
        if budgets is not None and budgets.get(dept, 0) > 0:
            b = float(budgets[dept])
            usage = nxt / b
            level = "High" if usage > 1 else "Medium" if usage > 0.9 else "Low"
        else:
            b, usage = None, None
            growth = (nxt - float(series.tail(6).mean())) / max(float(series.tail(6).mean()), 1)
            level = "High" if growth > 0.25 else "Medium" if growth > 0.1 else "Low"
        levels.append(level)
        budget_rows.append({"department": dept, "last": last, "last_fmt": inr(last), "next": nxt, "next_fmt": inr(nxt),
                            "budget": b, "budget_fmt": inr(b) if b else "—",
                            "usage": None if usage is None else round(usage * 100, 1), "level": level})
    budget_rows.sort(key=lambda r: -(r["usage"] or 0))

    # risk items = each department's budget outlook, plus one item for the anomaly situation
    anomaly_rate = len(anomalies) / len(df)
    risk = risk_summary(levels + ["High" if anomaly_rate > 0.015 else "Medium" if anomaly_rate > 0.005 else "Low"])
    total = df["Amount"].sum()
    by_cat = df.groupby("Category")["Amount"].sum().sort_values(ascending=False)
    growth_next = (fc["next_value"] - fc["last_value"]) / max(fc["last_value"], 1)

    insights, alerts = [], []
    insights.append(f"{len(anomalies)} unusual transactions found ({pct(len(anomalies) / len(df))} of all), worth {inr(anomalies['Amount'].sum())}.")
    insights.append(f"Next month's expenditure is estimated at {inr(fc['next_value'])} ({'+' if growth_next >= 0 else ''}{growth_next * 100:.1f}% vs last month).")
    if fc["trend_per_month"] > 0:
        insights.append(f"Spending is rising by about {inr(fc['trend_per_month'])} every month.")
    insights.append(f"Largest expense category: {by_cat.index[0]} ({pct(by_cat.iloc[0] / total)} of total).")

    if len(anomalies):
        alerts.append({"level": "High" if len(anomalies) / len(df) > 0.01 else "Medium",
                       "title": f"{len(anomalies)} unusual transactions detected",
                       "message": f"Largest: {anomalies.iloc[0]['Category']} expense of {inr(anomalies.iloc[0]['Amount'])} "
                                  f"in {anomalies.iloc[0]['Department']} ({anomalies.iloc[0]['times_usual']:.1f}× the usual amount).",
                       "evidence": "Isolation Forest anomaly detection + robust z-score > 3"})
    for r in budget_rows:
        if r["level"] in ("High", "Medium") and r["usage"] is not None:
            alerts.append({"level": r["level"], "title": f"{r['department']} may exceed its budget",
                           "message": f"Next month's spend is forecast at {r['next_fmt']} against a budget of {r['budget_fmt']} ({r['usage']}%).",
                           "evidence": "Trend forecast of the last 6 months"})
            if r["level"] == "High":
                insights.append(f"{r['department']} is forecast to overshoot its budget ({r['usage']}% of budget).")

    anomaly_table = [{
        "id": str(r.get("TransactionID", "-")), "date": r["Date"].strftime("%d %b %Y"), "department": r["Department"],
        "category": r["Category"], "amount": inr(r["Amount"]), "times": round(float(r["times_usual"]), 1),
        "payment": r.get("PaymentType", "-")} for _, r in anomalies.head(25).iterrows()]

    normal = df[~df["anomaly"]].sample(min(600, int((~df["anomaly"]).sum())), random_state=1)
    return {
        "risk": risk,
        "anomaly_count": len(anomalies),
        "risk_items_label": "departments' budget outlook",
        "kpis": [
            {"label": "Total expenditure", "value": inr(total), "sub": f"{num(len(df))} transactions", "icon": "wallet2", "tone": "blue"},
            {"label": "Avg monthly spend", "value": inr(monthly.mean()), "sub": f"over {len(monthly)} months", "icon": "calendar3", "tone": "violet"},
            {"label": "Unusual transactions", "value": num(len(anomalies)), "sub": inr(anomalies["Amount"].sum()) + " flagged", "icon": "exclamation-octagon", "tone": "red"},
            {"label": "Next month estimate", "value": inr(fc["next_value"]), "sub": f"{'+' if growth_next >= 0 else ''}{growth_next * 100:.1f}% vs last month", "icon": "graph-up", "tone": "amber"},
        ],
        "insights": insights[:5],
        "alerts": alerts,
        "charts": {
            "forecast": fc,
            "category": {"labels": by_cat.index.tolist(), "values": by_cat.round(0).tolist()},
            "budget": {"labels": [r["department"] for r in budget_rows], "next": [round(r["next"]) for r in budget_rows],
                       "budget": [round(r["budget"] or 0) for r in budget_rows]},
            "scatter": {"normal": [{"x": d.strftime("%Y-%m-%d"), "y": round(a, 0)} for d, a in zip(normal["Date"], normal["Amount"])],
                        "anomaly": [{"x": d.strftime("%Y-%m-%d"), "y": round(a, 0)} for d, a in zip(anomalies["Date"], anomalies["Amount"])]},
        },
        "budget_table": budget_rows,
        "table": anomaly_table,
        "model": {"name": "Isolation Forest + Linear Regression", "task": "Anomaly detection & expenditure forecasting",
                  "metrics": {"forecast_accuracy": round(fc["accuracy"], 3) if fc["accuracy"] is not None else None,
                              "mape": round(fc["mape"], 3) if fc["mape"] is not None else None,
                              "anomaly_rate": round(len(anomalies) / len(df), 4)},
                  "comparison": [], "trained_on": len(df), "tested_on": 3},
        "export": anomalies.drop(columns=["month", "iso_flag", "anomaly"]).rename(columns={"times_usual": "times_usual_amount"}),
    }
