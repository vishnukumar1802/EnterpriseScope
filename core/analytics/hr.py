"""
hr.py - HR ANALYSIS: employee attrition prediction.

  Pattern analysis : attrition rate by department / overtime / travel / satisfaction, correlations
  Prediction       : classification model (Logistic Regression vs Random Forest - best F1 wins)
                     gives every CURRENT employee a probability of leaving -> Low / Medium / High risk
  Explanation      : feature importance (what drives attrition) + the warning signs of each employee
                     + SHAP "why" breakdown for every high-risk employee (see explain.py)
  What-if          : the trained model is saved so managers can test changes (see simulate.py)
Note: Gender is deliberately NOT used as a model input (fairness - we must not predict on gender).
"""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score,
                             roc_curve)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .common import num, pct, risk_summary
from .explain import explain_rows
from .preprocess import DataValidationError

NUMERIC = ["Age", "DistanceFromHome", "MonthlyIncome", "JobSatisfaction", "EnvironmentSatisfaction",
           "WorkLifeBalance", "PercentSalaryHike", "TotalWorkingYears", "YearsAtCompany", "YearsSinceLastPromotion"]
CATEGORICAL = ["OverTime", "BusinessTravel", "Department", "JobRole"]
NICE = {"OverTime": "Overtime", "BusinessTravel": "Business travel", "JobSatisfaction": "Job satisfaction",
        "EnvironmentSatisfaction": "Environment satisfaction", "WorkLifeBalance": "Work-life balance",
        "PercentSalaryHike": "Salary hike %", "TotalWorkingYears": "Total experience",
        "YearsAtCompany": "Years at company", "YearsSinceLastPromotion": "Years since promotion",
        "MonthlyIncome": "Monthly income", "DistanceFromHome": "Distance from home", "JobRole": "Job role"}


def _yes(series: pd.Series) -> pd.Series:
    s = series.astype(str).str.strip().str.lower()
    return s.isin(["yes", "y", "1", "true", "left", "resigned", "exited"]).astype(int)


def _rate_by(df, col):
    g = df.groupby(col)["_left"].agg(["mean", "count"]).reset_index().sort_values("mean", ascending=False)
    return {"labels": g[col].astype(str).tolist(), "rates": (g["mean"] * 100).round(1).tolist(),
            "counts": g["count"].tolist()}


def _reasons(row, income_q25):
    r = []
    if str(row.get("OverTime", "")).lower() in ("yes", "y", "1", "true"):
        r.append("Works overtime")
    if row.get("JobSatisfaction", 5) <= 2:
        r.append("Low job satisfaction")
    if row.get("EnvironmentSatisfaction", 5) <= 1:
        r.append("Unhappy with work environment")
    if row.get("MonthlyIncome", 1e9) < income_q25:
        r.append("Below-average income")
    if row.get("BusinessTravel") == "Travel_Frequently":
        r.append("Travels frequently")
    if row.get("YearsSinceLastPromotion", 0) >= 5:
        r.append("No promotion in 5+ years")
    if row.get("WorkLifeBalance", 5) <= 1:
        r.append("Poor work-life balance")
    if row.get("DistanceFromHome", 0) >= 20:
        r.append("Long commute")
    return r[:3] or ["Combination of smaller factors"]


def analyze(df: pd.DataFrame) -> dict:
    df = df.copy()
    df["_left"] = _yes(df["Attrition"])
    if df["_left"].nunique() < 2:
        raise DataValidationError("The Attrition column must contain both leavers (Yes) and stayers (No) to train the model.")

    nums = [c for c in NUMERIC if c in df.columns]
    cats = [c for c in CATEGORICAL if c in df.columns]
    X, y = df[nums + cats], df["_left"]
    prep = ColumnTransformer([
        ("num", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), nums),
        ("cat", Pipeline([("impute", SimpleImputer(strategy="most_frequent")),
                          ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), cats),
    ])
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

    candidates = {
        "Logistic Regression": LogisticRegression(max_iter=2000, class_weight="balanced"),
        "Random Forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=3, class_weight="balanced",
                                                random_state=42, n_jobs=-1),
    }
    comparison, best = [], None
    for name, est in candidates.items():
        pipe = Pipeline([("prep", prep), ("model", est)]).fit(X_train, y_train)
        pred, proba = pipe.predict(X_test), pipe.predict_proba(X_test)[:, 1]
        m = {"model": name, "accuracy": accuracy_score(y_test, pred), "precision": precision_score(y_test, pred, zero_division=0),
             "recall": recall_score(y_test, pred), "f1": f1_score(y_test, pred), "roc_auc": roc_auc_score(y_test, proba)}
        comparison.append(m)
        if best is None or m["f1"] > best[1]["f1"]:
            best = (pipe, m, pred, proba)
    model, metrics, best_pred, best_proba = best
    # diagnostics for the Model Performance page
    cm = confusion_matrix(y_test, best_pred, labels=[0, 1]).tolist()
    fpr, tpr, _ = roc_curve(y_test, best_proba)
    keep = np.unique(np.linspace(0, len(fpr) - 1, min(40, len(fpr))).astype(int))
    roc = {"fpr": [round(float(v), 3) for v in fpr[keep]], "tpr": [round(float(v), 3) for v in tpr[keep]]}

    imp = permutation_importance(model, X_test, y_test, n_repeats=8, random_state=42, scoring="f1")
    importance = sorted(zip(X.columns, imp.importances_mean), key=lambda t: -t[1])[:8]

    # ---- predict for CURRENT employees (those who have not left)
    current = df[df["_left"] == 0].copy()
    current["prob"] = model.predict_proba(current[nums + cats])[:, 1]
    current["level"] = np.select([current["prob"] >= 0.6, current["prob"] >= 0.35], ["High", "Medium"], "Low")
    income_q25 = df["MonthlyIncome"].quantile(0.25)
    risk = risk_summary(current["level"])
    expected_leavers = float(current["prob"].sum())
    pred_rate = float((current["prob"] >= 0.5).mean())

    top = current.sort_values("prob", ascending=False).head(25)
    table = [{
        "id": str(r["EmployeeNumber"]), "department": r.get("Department", "-"), "role": r.get("JobRole", "-"),
        "age": int(r["Age"]), "overtime": r.get("OverTime", "-"), "satisfaction": int(r["JobSatisfaction"]),
        "income": num(r["MonthlyIncome"]), "prob": round(float(r["prob"]) * 100, 1), "level": r["level"],
        "reasons": _reasons(r, income_q25)} for _, r in top.iterrows()]

    # ---- explainable AI: SHAP breakdown for each high-risk employee shown in the table
    background = X_train.sample(min(100, len(X_train)), random_state=1)
    for row, why in zip(table, explain_rows(model, top, background, nums, cats)):
        row["why"] = why

    # ---- pattern analysis
    overall = df["_left"].mean()
    by_dept = _rate_by(df, "Department")
    patterns = {"department": by_dept, "overtime": _rate_by(df, "OverTime"),
                "satisfaction": _rate_by(df.assign(JobSatisfaction=df["JobSatisfaction"].round().astype(int)), "JobSatisfaction")}
    if "BusinessTravel" in df.columns:
        patterns["travel"] = _rate_by(df, "BusinessTravel")
    corr = df[nums + ["_left"]].corr()["_left"].drop("_left").sort_values(key=abs, ascending=False).head(6)

    # ---- insights and alerts
    ot = patterns["overtime"]
    ot_rates = dict(zip([s.lower() for s in ot["labels"]], ot["rates"]))
    insights, alerts = [], []
    if "yes" in ot_rates and "no" in ot_rates and ot_rates["no"] > 0:
        ratio = ot_rates["yes"] / ot_rates["no"]
        insights.append(f"Employees working overtime leave {ratio:.1f}× more often ({ot_rates['yes']}% vs {ot_rates['no']}%).")
        if ratio >= 2:
            alerts.append({"level": "Medium", "title": "Overtime strongly linked to attrition",
                           "message": f"Attrition is {ot_rates['yes']}% for overtime workers vs {ot_rates['no']}% for others.",
                           "evidence": "Pattern analysis on historical employee records"})
    for label, rate, count in zip(by_dept["labels"], by_dept["rates"], by_dept["counts"]):
        if count >= 20 and rate / 100 >= overall * 1.25:
            lvl = "High" if rate / 100 >= overall * 1.5 else "Medium"
            alerts.append({"level": lvl, "title": f"High attrition in {label}",
                           "message": f"{label} attrition is {rate}% vs company average {overall * 100:.1f}%.",
                           "evidence": f"{count} employees analysed in {label}"})
            insights.append(f"{label} has unusually high turnover: {rate}% vs {overall * 100:.1f}% overall.")
    n_high = risk["counts"]["High"]
    if n_high:
        alerts.append({"level": "High" if n_high >= 10 else "Medium", "title": f"{n_high} employees at high attrition risk",
                       "message": f"The ML model predicts {n_high} current employees have a 60%+ probability of leaving.",
                       "evidence": f"{metrics['model']} · F1 {metrics['f1']:.2f} · ROC-AUC {metrics['roc_auc']:.2f}"})
    top_driver = NICE.get(importance[0][0], importance[0][0])
    insights.insert(0, f"Biggest driver of attrition: {top_driver}.")
    insights.append(f"About {expected_leavers:.0f} of {len(current)} current employees are expected to leave based on predicted probabilities.")

    return {
        "risk": risk,
        "anomaly_count": 0,
        "risk_items_label": "current employees",
        "kpis": [
            {"label": "Employees analysed", "value": num(len(df)), "sub": f"{len(current)} currently employed", "icon": "people", "tone": "blue"},
            {"label": "Historical attrition", "value": pct(overall), "sub": f"{int(df['_left'].sum())} employees left", "icon": "box-arrow-right", "tone": "amber"},
            {"label": "High-risk employees", "value": num(n_high), "sub": f"{risk['counts']['Medium']} at medium risk", "icon": "exclamation-triangle", "tone": "red"},
            {"label": "Model F1-score", "value": f"{metrics['f1']:.2f}", "sub": metrics["model"], "icon": "cpu", "tone": "violet"},
        ],
        "insights": insights[:5],
        "alerts": alerts,
        "charts": {
            "predicted": {"labels": ["Yes", "No"], "values": [round(pred_rate * 100, 2), round((1 - pred_rate) * 100, 2)]},
            "risk_levels": [risk["counts"][k] for k in ("Low", "Medium", "High")],
            "patterns": patterns,
            "importance": {"labels": [NICE.get(f, f) for f, _ in importance], "values": [round(float(v), 4) for _, v in importance]},
            "correlation": {"labels": [NICE.get(c, c) for c in corr.index], "values": corr.round(3).tolist()},
        },
        "table": table,
        "model": {"name": metrics["model"], "task": "Classification (will the employee leave?)",
                  "metrics": {k: round(float(v), 3) for k, v in metrics.items() if k != "model"},
                  "comparison": [{k: (round(float(v), 3) if k != "model" else v) for k, v in m.items()} for m in comparison],
                  "trained_on": len(X_train), "tested_on": len(X_test),
                  "confusion": cm, "roc": roc},
        # saved to disk (not to the database) so the what-if simulator can reuse the trained model
        "artifacts": {"kind": "hr", "model": model, "nums": nums, "cats": cats, "background": background,
                      "current": current[["EmployeeNumber"] + nums + cats].assign(prob=current["prob"]).reset_index(drop=True),
                      "options": {c: sorted(df[c].dropna().astype(str).unique().tolist()) for c in cats},
                      "ranges": {c: [float(df[c].min()), float(df[c].max())] for c in nums}},
        "export": current.assign(attrition_probability=(current["prob"] * 100).round(1), risk_level=current["level"])
                         .drop(columns=["_left", "prob", "level"]).sort_values("attrition_probability", ascending=False),
    }
