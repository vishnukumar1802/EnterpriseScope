"""common.py - helpers shared by all four department modules."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

LEVEL_POINTS = {"Low": 0, "Medium": 50, "High": 100}


def inr(value: float) -> str:
    """Format money the Indian way: ₹8.5L, ₹1.2Cr."""
    v = float(value)
    sign = "-" if v < 0 else ""
    v = abs(v)
    if v >= 1e7:
        return f"{sign}₹{v / 1e7:.2f}Cr"
    if v >= 1e5:
        return f"{sign}₹{v / 1e5:.2f}L"
    if v >= 1e3:
        return f"{sign}₹{v / 1e3:.1f}K"
    return f"{sign}₹{v:,.0f}"


def num(value: float) -> str:
    return f"{float(value):,.0f}"


def pct(value: float, digits=1) -> str:
    return f"{float(value) * 100:.{digits}f}%"


def risk_summary(levels) -> dict:
    """Department risk score (0-100) = average points of its assessed items (Low 0, Medium 50, High 100)."""
    levels = list(levels)
    counts = {lvl: levels.count(lvl) for lvl in LEVEL_POINTS}
    score = float(np.mean([LEVEL_POINTS[lvl] for lvl in levels])) if levels else 0.0
    return {"score": round(score, 1), "level": level_for_score(score), "counts": counts}


def level_for_score(score: float) -> str:
    return "High" if score >= 50 else "Medium" if score >= 25 else "Low"


def _month_features(months: pd.DatetimeIndex, t: np.ndarray) -> np.ndarray:
    m = months.month.to_numpy()
    return np.column_stack([t, np.sin(2 * np.pi * m / 12), np.cos(2 * np.pi * m / 12)])


def forecast_monthly(series: pd.Series, horizon: int = 3) -> dict:
    """
    PREDICTIVE ANALYTICS for monthly totals.
    Linear Regression on [time trend, seasonal sine, seasonal cosine].
    Accuracy is checked by hiding the last 3 months, predicting them, and measuring the error (MAPE).
    """
    s = series.sort_index().astype(float)
    months = pd.DatetimeIndex(s.index)
    t = np.arange(len(s))
    X, y = _month_features(months, t), s.to_numpy()

    mape, holdout = None, None
    if len(s) >= 9:
        test_model = LinearRegression().fit(X[:-3], y[:-3])
        pred = test_model.predict(X[-3:])
        mape = float(np.mean(np.abs((y[-3:] - pred) / np.where(y[-3:] == 0, 1, y[-3:]))))
        holdout = {"labels": [m.strftime("%b %y") for m in months[-3:]],
                   "actual": [round(float(v), 2) for v in y[-3:]], "predicted": [round(float(v), 2) for v in pred]}

    model = LinearRegression().fit(X, y)
    fitted = model.predict(X)
    future_months = pd.date_range(months[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    future = model.predict(_month_features(future_months, np.arange(len(s), len(s) + horizon)))
    future = np.clip(future, 0, None)
    residual_sd = float(np.std(y - fitted))
    margin = 1.96 * residual_sd
    future_upper = np.clip(future + margin, 0, None)
    future_lower = np.clip(future - margin, 0, None)
    return {
        "labels": [m.strftime("%b %y") for m in months],
        "actual": [round(float(v), 2) for v in y],
        "fitted": [round(float(v), 2) for v in fitted],
        "future_labels": [m.strftime("%b %y") for m in future_months],
        "future": [round(float(v), 2) for v in future],
        "future_upper": [round(float(v), 2) for v in future_upper],
        "future_lower": [round(float(v), 2) for v in future_lower],
        "next_value": float(future[0]),
        "last_value": float(y[-1]),
        "mape": mape,
        "holdout": holdout,
        "accuracy": None if mape is None else max(0.0, 1 - mape),
        "trend_per_month": float(model.coef_[0]),
        "residual_sd": residual_sd,
        "residuals": [float(v) for v in (y - fitted)],
    }


def to_json_safe(obj):
    """Convert numpy / pandas values so the result can be stored as JSON in the database."""
    if isinstance(obj, dict):
        return {str(k): to_json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_json_safe(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        return None if np.isnan(obj) else float(obj)
    if isinstance(obj, (pd.Timestamp,)):
        return obj.strftime("%Y-%m-%d")
    if isinstance(obj, np.bool_):
        return bool(obj)
    return obj
