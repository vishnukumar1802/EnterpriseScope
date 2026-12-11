"""
sales.py - SALES ANALYSIS: future sales + declining products/regions + unusual months.

  Prediction        : monthly revenue forecast (Linear Regression with trend + seasonality)
  Decline detection : compares the last 3 months with the 3 months before, for every product
                      sub-category and region -> Low / Medium / High decline risk
  Anomaly detection : months whose revenue is far from the model's expected value (residual > 2 SD)
"""

import pandas as pd

from .common import forecast_monthly, inr, num, pct, risk_summary


def _decline(df: pd.DataFrame, col: str) -> list:
    rows = []
    months = sorted(df["month"].unique())
    if len(months) < 6:
        return rows
    last3, prev3 = months[-3:], months[-6:-3]
    for key, g in df.groupby(col):
        recent = g[g["month"].isin(last3)]["Sales"].sum()
        before = g[g["month"].isin(prev3)]["Sales"].sum()
        if before <= 0:
            continue
        change = (recent - before) / before
        level = "High" if change <= -0.2 else "Medium" if change <= -0.08 else "Low"
        trend = g.groupby("month")["Sales"].sum().reindex(months, fill_value=0).tail(8)
        rows.append({"name": str(key), "type": col, "recent": inr(recent), "before": inr(before),
                     "change": round(change * 100, 1), "level": level, "spark": trend.round(0).tolist()})
    return sorted(rows, key=lambda r: r["change"])


def analyze(df: pd.DataFrame) -> dict:
    df = df.copy()
    df["month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    monthly = df.groupby("month")["Sales"].sum()
    if len(monthly) < 6:
        from .preprocess import DataValidationError
        raise DataValidationError("Sales forecasting needs at least 6 months of order history.")
    fc = forecast_monthly(monthly)

    # unusual months (residual anomaly)
    sd = fc["residual_sd"] or 1
    unusual = [{"month": lbl, "actual": inr(a), "expected": inr(f), "diff": round((a - f) / f * 100, 1)}
               for lbl, a, f, r in zip(fc["labels"], fc["actual"], fc["fitted"], fc["residuals"]) if abs(r) > 2 * sd]

    decline_rows = []
    for col in ("Sub-Category", "Region"):
        if col in df.columns:
            decline_rows += _decline(df, col)
    levels = [r["level"] for r in decline_rows] or ["Low"]
    growth_next = (fc["next_value"] - fc["last_value"]) / max(fc["last_value"], 1)
    if growth_next < -0.1:
        levels.append("High")
    risk = risk_summary(levels)

    total = df["Sales"].sum()
    orders = df["Order ID"].nunique() if "Order ID" in df.columns else len(df)
    margin = df["Profit"].sum() / total if "Profit" in df.columns and total else None
    by_region = df.groupby("Region")["Sales"].sum().sort_values(ascending=False) if "Region" in df.columns else None
    by_cat = df.groupby("Category")["Sales"].sum().sort_values(ascending=False) if "Category" in df.columns else None

    insights, alerts = [], []
    insights.append(f"Next month's sales are forecast at {inr(fc['next_value'])} ({'+' if growth_next >= 0 else ''}{growth_next * 100:.1f}% vs last month).")
    declining = [r for r in decline_rows if r["level"] == "High"]
    for r in declining[:4]:
        label = "Product line" if r["type"] == "Sub-Category" else "Region"
        insights.append(f"{label} '{r['name']}' fell {abs(r['change'])}% in the last 3 months.")
        alerts.append({"level": "High", "title": f"Declining sales: {r['name']}",
                       "message": f"{label} '{r['name']}' revenue dropped from {r['before']} to {r['recent']} ({r['change']}%) "
                                  "comparing the last 3 months with the 3 months before.",
                       "evidence": "Decline detection on monthly revenue"})
    for r in [r for r in decline_rows if r["level"] == "Medium"][:3]:
        alerts.append({"level": "Medium", "title": f"Slowing sales: {r['name']}",
                       "message": f"Revenue changed {r['change']}% over the last 3 months.", "evidence": "Decline detection on monthly revenue"})
    if growth_next < -0.1:
        alerts.append({"level": "High", "title": "Sales expected to drop next month",
                       "message": f"Forecast {inr(fc['next_value'])} vs {inr(fc['last_value'])} last month.",
                       "evidence": "Linear Regression forecast (trend + seasonality)"})
    if by_region is not None:
        insights.append(f"Top region: {by_region.index[0]} ({pct(by_region.iloc[0] / total)} of revenue).")
    if unusual:
        insights.append(f"{len(unusual)} month(s) behaved unusually vs the expected pattern (e.g. {unusual[0]['month']}).")

    return {
        "risk": risk,
        "anomaly_count": len(unusual),
        "risk_items_label": "product lines & regions",
        "kpis": [
            {"label": "Total revenue", "value": inr(total), "sub": f"{len(monthly)} months of data", "icon": "currency-rupee", "tone": "blue"},
            {"label": "Orders", "value": num(orders), "sub": f"avg {inr(total / max(orders, 1))} per order", "icon": "receipt", "tone": "violet"},
            {"label": "Profit margin", "value": pct(margin) if margin is not None else "—", "sub": inr(df["Profit"].sum()) + " profit" if margin is not None else "no profit column", "icon": "piggy-bank", "tone": "green"},
            {"label": "Next month forecast", "value": inr(fc["next_value"]), "sub": f"{'+' if growth_next >= 0 else ''}{growth_next * 100:.1f}% vs last month", "icon": "graph-up-arrow", "tone": "amber"},
        ],
        "insights": insights[:5],
        "alerts": alerts,
        "charts": {
            "forecast": fc,
            "region": None if by_region is None else {"labels": by_region.index.tolist(), "values": by_region.round(0).tolist()},
            "category": None if by_cat is None else {"labels": by_cat.index.tolist(), "values": by_cat.round(0).tolist()},
            "change": {"labels": [r["name"] for r in decline_rows if r["type"] == "Sub-Category"],
                       "values": [r["change"] for r in decline_rows if r["type"] == "Sub-Category"]},
        },
        "table": decline_rows,
        "unusual": unusual,
        "model": {"name": "Linear Regression (trend + seasonality)", "task": "Sales forecasting & decline detection",
                  "metrics": {"forecast_accuracy": round(fc["accuracy"], 3) if fc["accuracy"] is not None else None,
                              "mape": round(fc["mape"], 3) if fc["mape"] is not None else None},
                  "comparison": [], "trained_on": len(monthly), "tested_on": 3},
        "export": pd.DataFrame({"month": fc["labels"] + fc["future_labels"],
                                "actual_sales": fc["actual"] + [None] * len(fc["future"]),
                                "model_expected": fc["fitted"] + fc["future"],
                                "type": ["history"] * len(fc["actual"]) + ["forecast"] * len(fc["future"])}),
    }
