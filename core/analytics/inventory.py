"""
inventory.py - INVENTORY ANALYSIS: demand forecast + stock shortage prediction + unusual demand.

  Prediction        : Random Forest Regressor predicts NEXT month's demand of every product.
                      It learns "how will next month compare with the recent 3-month average?"
                      from the recent ups/downs and the season (month of year). Predicting this
                      RATIO (instead of raw units) lets one model work for big and small products.
  Shortage risk     : days of stock left = stock on hand / predicted daily demand
                      High   -> stock runs out BEFORE a new delivery can arrive (days left < lead time)
                      Medium -> less than 10 days of safety margin
  Anomaly detection : latest month's demand vs the product's own history (z-score > 2.5 = unusual spike)
"""

import math

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

from .common import num, risk_summary
from .preprocess import DataValidationError

FEATURES = ["r1", "r2", "r3", "m_sin", "m_cos"]


def _row_features(lags, month) -> dict:
    """lags = [last month, 2 months ago, 3 months ago] demand."""
    base = max(float(np.mean(lags)), 1.0)
    return {"r1": lags[0] / base, "r2": lags[1] / base, "r3": lags[2] / base, "base": base,
            "m_sin": np.sin(2 * np.pi * month.month / 12), "m_cos": np.cos(2 * np.pi * month.month / 12)}


def _training_rows(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for pid, g in df.groupby("ProductID"):
        g = g.sort_values("Month")
        s, months = g["UnitsSold"].to_numpy(dtype=float), g["Month"].tolist()
        for i in range(3, len(s)):
            f = _row_features([s[i - 1], s[i - 2], s[i - 3]], months[i])
            f.update(ProductID=pid, Month=months[i], actual=s[i], target=s[i] / f["base"])
            rows.append(f)
    return pd.DataFrame(rows)


def analyze(df: pd.DataFrame) -> dict:
    df = df.copy()
    df["Month"] = df["Month"].dt.to_period("M").dt.to_timestamp()
    agg = {c: "first" for c in df.columns if c not in ("ProductID", "Month", "UnitsSold", "StockOnHand")}
    df = df.groupby(["ProductID", "Month"], as_index=False).agg({**agg, "UnitsSold": "sum", "StockOnHand": "last"})
    if "ProductName" not in df.columns:
        df["ProductName"] = df["ProductID"]
    months = sorted(df["Month"].unique())
    if len(months) < 6:
        raise DataValidationError("Demand forecasting needs at least 6 months of history per product.")

    data = _training_rows(df)
    test_months = months[-3:]
    tr, te = data[~data["Month"].isin(test_months)], data[data["Month"].isin(test_months)]
    model = RandomForestRegressor(n_estimators=300, min_samples_leaf=3, random_state=42, n_jobs=-1)
    model.fit(tr[FEATURES], tr["target"])
    te_pred = model.predict(te[FEATURES]) * te["base"]
    mae = mean_absolute_error(te["actual"], te_pred)
    naive_mae = mean_absolute_error(te["actual"], te["r1"] * te["base"])     # "same as last month" guess
    mape = float(np.mean(np.abs(te["actual"] - te_pred) / te["actual"].replace(0, 1)))
    hold = te.assign(pred=te_pred.to_numpy(), naive=(te["r1"] * te["base"]).to_numpy()).groupby("Month")[["actual", "pred", "naive"]].sum()
    holdout = {"labels": [m.strftime("%b %y") for m in hold.index], "actual": hold["actual"].round(0).tolist(),
               "predicted": hold["pred"].round(0).tolist(), "naive": hold["naive"].round(0).tolist()}
    model.fit(data[FEATURES], data["target"])            # refit on all history for the real forecast

    # ---- forecast next month for each product
    next_month = months[-1] + pd.offsets.MonthBegin(1)
    rows, levels = [], []
    for pid, g in df.groupby("ProductID"):
        g = g.sort_values("Month")
        last = g.iloc[-1]
        s = g["UnitsSold"].to_numpy(dtype=float)
        f = _row_features([s[-1], s[-2], s[-3]], next_month)
        forecast = max(0.0, float(model.predict(pd.DataFrame([f])[FEATURES])[0]) * f["base"])
        lead = float(last["LeadTimeDays"]) if "LeadTimeDays" in g.columns else 14.0
        stock = float(last["StockOnHand"])
        cover = stock / (forecast / 30) if forecast > 0 else 999.0
        level = "High" if cover < lead else "Medium" if cover < lead + 10 else "Low"
        safety = 0.5 * float(np.std(s[-6:]))
        reorder = max(0, math.ceil(forecast * (lead + 30) / 30 + safety - stock))
        hist, cur = s[:-1], s[-1]
        z = (cur - hist.mean()) / (hist.std() or 1)
        levels.append(level)
        rows.append({"id": str(pid), "name": str(last["ProductName"]), "category": str(last.get("Category", "-")),
                     "warehouse": str(last.get("Warehouse", "-")), "stock": int(stock), "stock_fmt": num(stock),
                     "last_demand": int(cur), "forecast": int(round(forecast)), "cover": round(min(cover, 999), 1),
                     "lead": int(lead), "reorder": int(reorder), "level": level, "z": round(float(z), 2),
                     "spike": bool(z > 2.5),
                     "stockout": "Out of stock" if stock <= 0 else
                     (months[-1] + pd.offsets.MonthEnd(0) + pd.Timedelta(days=min(cover, 999))).strftime("%d %b %Y")})
    rows.sort(key=lambda r: r["cover"])
    risk = risk_summary(levels)

    total_hist = df.groupby("Month")["UnitsSold"].sum()
    total_next = sum(r["forecast"] for r in rows)
    spikes = [r for r in rows if r["spike"]]
    need = [r for r in rows if r["level"] != "Low"]

    insights, alerts = [], []
    insights.append(f"Total demand next month is forecast at {num(total_next)} units "
                    f"({(total_next / max(total_hist.iloc[-1], 1) - 1) * 100:+.1f}% vs last month).")
    if need:
        first = rows[0]
        state = "is already out of stock" if first["stock"] <= 0 else f"has only {first['cover']} days of stock left"
        insights.append(f"{len(need)} product(s) need replenishment; {first['name']} {state}.")
    for r in spikes:
        insights.append(f"Unusual demand spike for {r['name']}: {r['last_demand']} units ({r['z']} SD above normal).")
        alerts.append({"level": "Medium", "title": f"Unusual demand: {r['name']}",
                       "message": f"Demand jumped to {r['last_demand']} units last month, far above its normal level (z = {r['z']}).",
                       "evidence": "Statistical anomaly detection (z-score > 2.5)"})
    for r in [r for r in rows if r["level"] != "Low"]:
        if r["stock"] <= 0:
            title = f"Out of stock: {r['name']}"
            msg = f"No stock left and {num(r['forecast'])} units are expected to be needed next month. " \
                  f"A new delivery takes {r['lead']} days. Suggested order: {num(r['reorder'])} units."
        else:
            title = f"{'Stock shortage predicted' if r['level'] == 'High' else 'Low stock'}: {r['name']}"
            msg = f"Only {r['cover']} days of stock left; a new delivery takes {r['lead']} days. " \
                  f"Expected to run out around {r['stockout']}. Suggested order: {num(r['reorder'])} units."
        alerts.append({"level": r["level"], "title": title, "message": msg,
                       "evidence": f"Random Forest demand forecast: {num(r['forecast'])} units next month"})
    by_cat = (df[df["Month"] == months[-1]].groupby("Category")["UnitsSold"].sum().sort_values(ascending=False)
              if "Category" in df.columns else None)
    improvement = (naive_mae - mae) / naive_mae if naive_mae else 0
    insights.append(f"The AI forecast is {improvement * 100:.0f}% more accurate than simply assuming 'same as last month'."
                    if improvement > 0 else "Demand is very stable - the AI forecast is close to last month's level.")

    return {
        "risk": risk,
        "anomaly_count": len(spikes),
        "risk_items_label": "products",
        "kpis": [
            {"label": "Products tracked", "value": num(len(rows)), "sub": f"{len(months)} months of history", "icon": "boxes", "tone": "blue"},
            {"label": "Current stock", "value": num(sum(r["stock"] for r in rows)), "sub": "units on hand", "icon": "box-seam", "tone": "violet"},
            {"label": "Forecast demand", "value": num(total_next), "sub": f"units in {next_month.strftime('%b %Y')}", "icon": "graph-up", "tone": "amber"},
            {"label": "Reorder needed", "value": num(len(need)), "sub": f"{risk['counts']['High']} critical", "icon": "truck", "tone": "red"},
        ],
        "insights": insights[:5],
        "alerts": alerts,
        "charts": {
            "demand": {"labels": [m.strftime("%b %y") for m in total_hist.index], "actual": total_hist.tolist(),
                       "future_label": next_month.strftime("%b %y"), "future": total_next},
            "cover": {"labels": [r["name"] for r in rows], "cover": [r["cover"] for r in rows], "lead": [r["lead"] for r in rows]},
            "category": None if by_cat is None else {"labels": by_cat.index.tolist(), "values": by_cat.tolist()},
        },
        "table": rows,
        "model": {"name": "Random Forest Regressor", "task": "Next-month demand forecasting",
                  "metrics": {"mae_units": round(mae, 1), "naive_mae_units": round(naive_mae, 1),
                              "forecast_accuracy": round(max(0, 1 - mape), 3), "mape": round(mape, 3)},
                  "comparison": [], "trained_on": len(tr), "tested_on": len(te), "holdout": holdout},
        "export": pd.DataFrame(rows).drop(columns=["stock_fmt", "z"]).rename(columns={
            "cover": "days_of_stock_left", "lead": "lead_time_days", "reorder": "suggested_order_qty", "level": "shortage_risk"}),
    }
