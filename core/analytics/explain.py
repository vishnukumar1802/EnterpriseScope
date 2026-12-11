"""
explain.py - EXPLAINABLE AI: why did the model give this employee this risk?

Uses SHAP (SHapley Additive exPlanations), an open-source method from game theory. For one prediction
it splits "risk of this employee - average risk" into a contribution from each input factor:

    predicted risk  =  average risk  +  overtime effect  +  satisfaction effect  +  ...

Positive contributions push the risk up, negative ones pull it down. Contributions are reported in
percentage points of probability, so "+18" means "this factor adds 18 percentage points of risk".
"""

import numpy as np
import shap

NICE = {"OverTime": "Overtime", "BusinessTravel": "Business travel", "JobSatisfaction": "Job satisfaction",
        "EnvironmentSatisfaction": "Environment satisfaction", "WorkLifeBalance": "Work-life balance",
        "PercentSalaryHike": "Salary hike %", "TotalWorkingYears": "Total experience",
        "YearsAtCompany": "Years at company", "YearsSinceLastPromotion": "Years since promotion",
        "MonthlyIncome": "Monthly income", "DistanceFromHome": "Distance from home", "JobRole": "Job role"}


def _feature_groups(prep, cats):
    """Map every column produced by the pre-processing step back to the original input column."""
    groups = []
    for name in prep.get_feature_names_out():
        kind, rest = name.split("__", 1)
        if kind == "num":
            groups.append(rest)
        else:   # one-hot column such as "OverTime_Yes" -> "OverTime"
            groups.append(next(c for c in sorted(cats, key=len, reverse=True) if rest.startswith(c + "_")))
    return groups


def _display(value):
    if isinstance(value, (float, np.floating)):
        return f"{value:,.0f}" if abs(value) >= 100 else f"{value:g}"
    return str(value)


def explain_rows(pipe, rows, background, nums, cats, top=6):
    """Return, for each row, the predicted probability and the biggest factor contributions."""
    prep, est = pipe.named_steps["prep"], pipe.named_steps["model"]
    feats = nums + cats
    Xt = np.asarray(prep.transform(rows[feats]), dtype=float)
    probs = est.predict_proba(Xt)[:, 1]

    if hasattr(est, "estimators_"):          # Random Forest -> TreeExplainer, compared against real employees
        Bt = np.asarray(prep.transform(background[feats]), dtype=float)
        explainer = shap.TreeExplainer(est, data=Bt, feature_perturbation="interventional", model_output="probability")
        sv = explainer.shap_values(Xt, check_additivity=False)
        sv = sv[1] if isinstance(sv, list) else (sv[..., 1] if np.ndim(sv) == 3 else sv)
        base = explainer.expected_value
        base = float(base[1]) if np.ndim(base) else float(base)
    else:                                     # Logistic Regression -> LinearExplainer (log-odds units)
        Bt = np.asarray(prep.transform(background[feats]), dtype=float)
        sv = np.asarray(shap.LinearExplainer(est, Bt).shap_values(Xt))
        base = float(est.predict_proba(Bt)[:, 1].mean())
        # rescale so the contributions add up exactly to (this employee's risk - average risk)
        total = sv.sum(axis=1)
        scale = np.where(np.abs(total) > 1e-9, (probs - base) / np.where(total == 0, 1, total), 0.0)
        sv = sv * scale[:, None]

    groups = _feature_groups(prep, cats)
    out = []
    for i in range(len(Xt)):
        agg = {}
        for g, v in zip(groups, sv[i]):
            agg[g] = agg.get(g, 0.0) + float(v)
        ranked = sorted(agg.items(), key=lambda kv: -abs(kv[1]))[:top]
        out.append({
            "prob": round(float(probs[i]) * 100, 1),
            "base": round(base * 100, 1),
            "factors": [{"feature": NICE.get(f, f), "key": f, "value": _display(rows.iloc[i][f]),
                         "impact": round(v * 100, 1)} for f, v in ranked],
        })
    return out
