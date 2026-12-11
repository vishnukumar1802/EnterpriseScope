from django import template

register = template.Library()


@register.filter
def get(d, key):
    """{{ mydict|get:"key" }} - read a dictionary value inside a template."""
    try:
        return d.get(key)
    except AttributeError:
        return None


@register.filter
def initials(user):
    name = (user.get_full_name() or user.username or "?").split()
    return "".join(p[0] for p in name[:2]).upper()


@register.filter
def pct100(value):
    """0.873 -> '87.3%'"""
    try:
        return f"{float(value) * 100:.1f}%"
    except (TypeError, ValueError):
        return "—"


METRIC_LABELS = {"accuracy": "Accuracy", "precision": "Precision", "recall": "Recall", "f1": "F1-score",
                 "roc_auc": "ROC-AUC", "forecast_accuracy": "Forecast accuracy", "mape": "MAPE (error)",
                 "anomaly_rate": "Anomaly rate", "mae_units": "MAE (AI model)", "naive_mae_units": "MAE (naive guess)"}


@register.filter
def metric_label(key):
    return METRIC_LABELS.get(key, key.replace("_", " ").title())


@register.filter
def absval(value):
    try:
        return abs(float(value))
    except (TypeError, ValueError):
        return value


@register.filter
def risk_color(level):
    return {"High": "#dc2626", "Medium": "#f59e0b", "Low": "#16a34a"}.get(level, "#94a3b8")


@register.filter
def risk_icon(level):
    return {"High": "exclamation-octagon", "Medium": "exclamation-triangle", "Low": "info-circle"}.get(level, "info-circle")


@register.filter
def risk_tone(level):
    return {"High": "red", "Medium": "amber", "Low": "green"}.get(level, "blue")
