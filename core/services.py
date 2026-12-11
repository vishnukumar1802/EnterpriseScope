"""
services.py - connects the AI engine to the database.

process_dataset(dataset):
    1. run preprocessing + ML (core/analytics/engine.py)
    2. save the result JSON, a CSV export of the predictions and the trained model (for what-if)
    3. replace this department's alerts with the new ones and email High-risk alerts
    4. record the department's risk score (now + previous months) for the Risk Trend chart
    5. make this dataset the ACTIVE one for its department
"""

import io

import joblib
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from .analytics.engine import history, run
from .analytics.preprocess import DataValidationError
from .analytics.schemas import DEPARTMENTS
from .models import Alert, AnalysisResult, Dataset, RiskSnapshot
from .notify import notify_high_alerts

_MODEL_CACHE = {}


def process_dataset(dataset: Dataset, with_history: bool = True) -> bool:
    try:
        data, report, export, artifacts = run(dataset.file.path, dataset.department, with_artifacts=True)
        past = history(dataset.file.path, dataset.department) if with_history else {"points": [], "end": None}
    except DataValidationError as exc:
        dataset.status, dataset.error = "failed", str(exc)
        dataset.save()
        return False
    except Exception as exc:  # unexpected problem - keep the app running and show the reason
        dataset.status, dataset.error = "failed", f"Analysis failed: {exc}"
        dataset.save()
        return False

    with transaction.atomic():
        result, _ = AnalysisResult.objects.update_or_create(
            dataset=dataset, defaults={"department": dataset.department, "data": data})
        buf = io.StringIO()
        export.to_csv(buf, index=False)
        result.export_file.save(f"{dataset.department}_{dataset.pk}_results.csv", ContentFile(buf.getvalue().encode()), save=False)
        if artifacts is not None:
            if result.model_file:
                result.model_file.delete(save=False)
            mbuf = io.BytesIO()
            joblib.dump(artifacts, mbuf)
            result.model_file.save(f"{dataset.department}_{dataset.pk}_model.joblib", ContentFile(mbuf.getvalue()), save=False)
        result.save()

        Dataset.objects.filter(department=dataset.department).update(is_active=False)
        dataset.status, dataset.error, dataset.report = "analysed", "", report
        dataset.rows, dataset.is_active = report["rows_out"], True
        dataset.save()

        Alert.objects.filter(department=dataset.department, resolved=False).delete()
        Alert.objects.bulk_create([Alert(dataset=dataset, department=dataset.department, **a) for a in data["alerts"]])

        # risk trend: previous month-ends (backtest) + the current analysis
        RiskSnapshot.objects.filter(dataset=dataset).delete()
        snaps = [RiskSnapshot(dataset=dataset, department=dataset.department, as_of=d, score=r["score"], level=r["level"],
                              high_count=r["counts"]["High"], source="history") for d, r in past["points"]]
        risk = data["risk"]
        snaps.append(RiskSnapshot(dataset=dataset, department=dataset.department, as_of=past["end"] or timezone.localdate(),
                                  score=risk["score"], level=risk["level"], high_count=risk["counts"]["High"], source="live"))
        RiskSnapshot.objects.bulk_create(snaps)

    notify_high_alerts(dataset.department, data["alerts"])
    return True


def active_results() -> dict:
    """{dept: AnalysisResult or None} for the dataset currently active in each department."""
    found = {r.department: r for r in AnalysisResult.objects.filter(dataset__is_active=True).select_related("dataset")}
    return {d: found.get(d) for d in DEPARTMENTS}


def load_model(result: AnalysisResult):
    """Load the saved model bundle once and keep it in memory (used by the what-if simulator)."""
    if not result or not result.model_file:
        return None
    key = (result.pk, result.model_file.name)
    if key not in _MODEL_CACHE:
        with result.model_file.open("rb") as fh:
            _MODEL_CACHE.clear()
            _MODEL_CACHE[key] = joblib.load(fh)
    return _MODEL_CACHE[key]


def risk_trend(departments) -> dict:
    """Risk score per month for each department's active dataset (for the Risk Trend chart)."""
    snaps = RiskSnapshot.objects.filter(dataset__is_active=True, department__in=departments).order_by("as_of")
    series = {}
    for s in snaps:
        series.setdefault(s.department, {})[s.as_of] = s.score
    # x-axis only from departments that have a real trend (HR has a single undated point)
    labels = sorted({d for dept, pts in series.items() if len(pts) > 1 for d in pts})
    datasets = [{"label": DEPARTMENTS[d]["short"], "dept": d, "data": [series[d].get(x) for x in labels]}
                for d in departments if d in series and len(series[d]) > 1]
    single = [{"dept": d, "score": list(series[d].values())[0]} for d in departments if d in series and len(series[d]) == 1]
    return {"labels": [x.strftime("%b %y") for x in labels], "datasets": datasets, "single": single}
