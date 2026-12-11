"""views.py - one function per page. Each gathers data and hands it to an HTML template.

Every page respects ROLE-BASED ACCESS (see access.py): department heads only see their own department.
"""

import json
from statistics import mean

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import access
from .analytics import cross as cross_mod
from .analytics import simulate
from .analytics.common import level_for_score
from .analytics.preprocess import read_file
from .analytics.schemas import DEPARTMENTS, SAMPLE_FILES, SCHEMAS
from .exec_report import build_pdf, build_summary
from .forms import UploadForm
from .models import Alert, Dataset, EmailNotification
from .notify import email_enabled
from .services import active_results, load_model, process_dataset, risk_trend

LEVEL_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def _dept_or_404(dept):
    if dept not in DEPARTMENTS:
        raise Http404("Unknown department")
    return DEPARTMENTS[dept]


def _visible_results(user):
    allowed = access.allowed_departments(user)
    return {d: r for d, r in active_results().items() if d in allowed}


def _cross_department_insights(results: dict) -> list[tuple[str, str]]:
    """Derive cross-department risk correlations from currently active department results."""
    cross = []
    hr, fin, sales, inv = results.get("hr"), results.get("finance"), results.get("sales"), results.get("inventory")

    if hr and sales:
        hr_high = hr.data.get("risk", {}).get("counts", {}).get("High", 0)
        sales_declines = [a for a in sales.data.get("alerts", []) if a.get("level") == "High"]
        if hr_high > 0 and sales_declines:
            cross.append(("Cross-Dept", f"HR has {hr_high} high-risk attrition employees while Sales shows {len(sales_declines)} high-severity revenue decline(s) — workforce stability may impact recovery."))

    if fin and sales:
        fin_fc = fin.data.get("charts", {}).get("forecast")
        sales_fc = sales.data.get("charts", {}).get("forecast")
        if fin_fc and sales_fc and fin_fc.get("trend_per_month", 0) > 0 and sales_fc.get("trend_per_month", 0) < 0:
            cross.append(("Cross-Dept", "Operating expenses are trending upward while monthly sales trend is negative — margin pressure risk."))

    if inv and sales:
        inv_high = inv.data.get("risk", {}).get("counts", {}).get("High", 0)
        sales_fc = sales.data.get("charts", {}).get("forecast")
        if inv_high > 0 and sales_fc and sales_fc.get("next_value", 0) >= sales_fc.get("last_value", 0):
            cross.append(("Cross-Dept", f"{inv_high} inventory item(s) face stockout risk while Sales forecasts steady/growing demand — expedite replenishment to avoid lost orders."))

    return cross


def _cross_analysis(results):
    data = {d: r.data for d, r in results.items() if r}
    return cross_mod.analyse(data) if len(data) >= 2 else None


# ------------------------------------------------------------------------------- overview
@login_required
def overview(request):
    allowed = access.allowed_departments(request.user)
    results = _visible_results(request.user)
    cards, scores = [], []
    for key in allowed:
        r = results.get(key)
        if r:
            scores.append(r.risk_score)
        cards.append({"key": key, **DEPARTMENTS[key], "result": r, "data": r.data if r else None})

    enterprise = round(mean(scores), 1) if scores else 0
    open_alerts = sorted(Alert.objects.filter(resolved=False, department__in=allowed),
                         key=lambda a: (a.level_rank, -a.created_at.timestamp()))
    anomalies = sum(r.data.get("anomaly_count", 0) for r in results.values() if r)
    high_depts = [c["short"] for c in cards if c["result"] and c["result"].risk_level == "High"]

    sales = results["sales"].data["charts"]["forecast"] if results.get("sales") else None
    insights = [(c["short"], c["data"]["insights"][0]) for c in cards if c["data"] and c["data"]["insights"]]
    insights.extend(_cross_department_insights({d: results.get(d) for d in DEPARTMENTS}))
    predictions = []
    if results.get("sales"):
        predictions.append(("Sales", "Next month revenue", results["sales"].data["kpis"][3]["value"], "graph-up-arrow"))
    if results.get("finance"):
        predictions.append(("Finance", "Next month expenditure", results["finance"].data["kpis"][3]["value"], "cash-coin"))
    if results.get("hr"):
        predictions.append(("HR", "Employees likely to leave", results["hr"].data["kpis"][2]["value"], "people"))
    if results.get("inventory"):
        predictions.append(("Inventory", "Products to reorder", results["inventory"].data["kpis"][3]["value"], "box-seam"))

    by_dept = {k: {"High": 0, "Medium": 0} for k in allowed}
    for a in open_alerts:
        if a.level in ("High", "Medium"):
            by_dept[a.department][a.level] += 1

    return render(request, "core/overview.html", {
        "cards": cards, "enterprise_score": enterprise, "enterprise_level": level_for_score(enterprise),
        "datasets_count": Dataset.objects.filter(status="analysed", department__in=allowed).count(),
        "departments_analysed": len(scores), "department_total": len(allowed),
        "anomalies": anomalies, "high_depts": high_depts,
        "recent_alerts": open_alerts[:6], "insights": insights, "predictions": predictions,
        "cross": _cross_analysis(results), "no_access": not allowed, "show_pulse": "sales" in allowed,
        "chart_data": {
            "risk": {"labels": [c["short"] for c in cards], "values": [c["result"].risk_score if c["result"] else 0 for c in cards]},
            "sales": sales,
            "alerts": {"labels": [DEPARTMENTS[k]["short"] for k in by_dept],
                       "high": [v["High"] for v in by_dept.values()], "medium": [v["Medium"] for v in by_dept.values()]},
            "trend": risk_trend(allowed),
            "cross": (_cross_analysis(results) or {}).get("index_chart"),
        },
        "today": timezone.localdate(),
    })


# ------------------------------------------------------------------------------- departments
@login_required
def department(request, dept):
    meta = _dept_or_404(dept)
    access.require_department(request.user, dept)
    result = active_results()[dept]
    ctx = {"dept": dept, "meta": meta, "result": result, "data": result.data if result else None,
           "dept_alerts": Alert.objects.filter(department=dept, resolved=False)[:50]}
    if dept == "hr" and result:
        bundle = load_model(result)
        ctx["sim_fields"] = simulate.editable_fields(bundle) if bundle else []
    return render(request, f"core/dept_{dept}.html", ctx)


# ------------------------------------------------------------------------------- what-if API (HR)
def _hr_bundle(request):
    access.require_department(request.user, "hr")
    bundle = load_model(active_results()["hr"])
    if bundle is None:
        raise Http404("No HR model yet - upload or re-analyse the HR dataset.")
    return bundle


@login_required
def api_hr_employee(request, emp_id):
    try:
        return JsonResponse(simulate.employee(_hr_bundle(request), emp_id))
    except KeyError:
        return JsonResponse({"error": f"Employee {emp_id} is not a current employee in the active dataset."}, status=404)


@login_required
@require_POST
def api_hr_whatif(request):
    body = json.loads(request.body or "{}")
    try:
        return JsonResponse(simulate.employee_whatif(_hr_bundle(request), body.get("id"), body.get("changes", {})))
    except KeyError:
        return JsonResponse({"error": "Unknown employee."}, status=404)


@login_required
@require_POST
def api_hr_policy(request):
    b = json.loads(request.body or "{}")
    return JsonResponse(simulate.policy(
        _hr_bundle(request), overtime_cut_pct=float(b.get("overtime_cut_pct", 0)), extra_hike_pct=float(b.get("extra_hike_pct", 0)),
        satisfaction_boost=int(b.get("satisfaction_boost", 0)), promote_overdue=bool(b.get("promote_overdue", False))))


# ------------------------------------------------------------------------------- model performance
@login_required
def model_performance(request):
    results = _visible_results(request.user)
    rows = [{"key": k, **DEPARTMENTS[k], "result": r, "model": r.data.get("model") if r else None,
             "charts": r.data.get("charts") if r else None} for k, r in results.items()]
    chart_data = {}
    for row in rows:
        if not row["result"]:
            continue
        m, ch = row["model"], row["charts"]
        if row["key"] == "hr":
            chart_data["hr"] = {"roc": m.get("roc"), "confusion": m.get("confusion"), "comparison": m.get("comparison")}
        elif row["key"] in ("finance", "sales"):
            chart_data[row["key"]] = {"holdout": ch["forecast"].get("holdout")}
        elif row["key"] == "inventory":
            chart_data["inventory"] = {"holdout": m.get("holdout"), "mae": m["metrics"].get("mae_units"),
                                       "naive": m["metrics"].get("naive_mae_units")}
    return render(request, "core/models.html", {"rows": rows, "chart_data": chart_data})


# ------------------------------------------------------------------------------- datasets
@login_required
def datasets(request):
    allowed = access.allowed_departments(request.user)
    choices = [(k, DEPARTMENTS[k]["short"]) for k in allowed]
    if request.method == "POST":
        form = UploadForm(request.POST, request.FILES)
        form.fields["department"].choices = choices
        if form.is_valid():
            access.require_department(request.user, form.cleaned_data["department"])
            ds = Dataset.objects.create(name=form.cleaned_data["name"], department=form.cleaned_data["department"],
                                        file=form.cleaned_data["file"], uploaded_by=request.user)
            if process_dataset(ds):
                q = ds.report.get("quality", {})
                messages.success(request, f"“{ds.name}” was cleaned and analysed (data quality {q.get('score', '—')}/100, grade {q.get('grade', '—')}). "
                                          f"It is now the active {ds.get_department_display()} dataset.")
                return redirect("department", dept=ds.department)
            messages.error(request, f"“{ds.name}” could not be analysed: {ds.error}")
            return redirect("dataset_detail", pk=ds.pk)
        messages.error(request, "Please fix the errors in the upload form.")
    else:
        initial = request.GET.get("dept") if request.GET.get("dept") in allowed else (allowed[0] if allowed else None)
        form = UploadForm(initial={"department": initial})
        form.fields["department"].choices = choices

    schemas = [{"key": k, "short": DEPARTMENTS[k]["short"], "icon": DEPARTMENTS[k]["icon"],
                "required": list(s["required"]), "optional": list(s["optional"])} for k, s in SCHEMAS.items() if k in allowed]
    return render(request, "core/datasets.html", {
        "form": form, "can_upload": bool(allowed), "schemas": schemas,
        "datasets": Dataset.objects.filter(department__in=allowed).select_related("uploaded_by")})


@login_required
def dataset_detail(request, pk):
    ds = get_object_or_404(Dataset, pk=pk)
    access.require_department(request.user, ds.department)
    preview_cols, preview_rows = [], []
    try:
        df = read_file(ds.file.path).head(12)
        preview_cols = list(df.columns)
        preview_rows = df.astype(str).replace("nan", "—").values.tolist()
    except Exception:
        pass
    quality_rows = [("Completeness", "completeness", "35%", "cells filled in"), ("Validity", "validity", "25%", "rows with usable values"),
                    ("Uniqueness", "uniqueness", "20%", "rows that are not duplicates"), ("Coverage", "coverage", "20%", "optional columns provided")]
    return render(request, "core/dataset_detail.html", {"ds": ds, "cols": preview_cols, "rows": preview_rows,
                                                        "quality": (ds.report or {}).get("quality"), "quality_rows": quality_rows})


@login_required
@require_POST
def dataset_activate(request, pk):
    ds = get_object_or_404(Dataset, pk=pk)
    access.require_department(request.user, ds.department)
    if process_dataset(ds):
        messages.success(request, f"“{ds.name}” re-analysed and set as the active {ds.get_department_display()} dataset.")
    else:
        messages.error(request, ds.error)
    nxt = request.POST.get("next")
    return redirect(nxt) if nxt and nxt.startswith("/") else redirect("dataset_detail", pk=pk)


@login_required
@require_POST
def dataset_delete(request, pk):
    ds = get_object_or_404(Dataset, pk=pk)
    access.require_department(request.user, ds.department)
    dept, was_active, name = ds.department, ds.is_active, ds.name
    ds.file.delete(save=False)
    if hasattr(ds, "result"):
        if ds.result.export_file:
            ds.result.export_file.delete(save=False)
        if ds.result.model_file:
            ds.result.model_file.delete(save=False)
    ds.delete()
    if was_active:   # fall back to the newest remaining dataset of that department
        nxt = Dataset.objects.filter(department=dept, status="analysed").first()
        if nxt:
            process_dataset(nxt)
    messages.success(request, f"Deleted “{name}”.")
    return redirect("datasets")


@login_required
def sample_template(request, dept):
    _dept_or_404(dept)
    access.require_department(request.user, dept)
    path = settings.SAMPLE_DATA_DIR / SAMPLE_FILES[dept][1]
    return FileResponse(open(path, "rb"), as_attachment=True, filename=f"{dept}_sample_template.csv")


# ------------------------------------------------------------------------------- alerts
@login_required
def alerts(request):
    allowed = access.allowed_departments(request.user)
    if request.method == "POST":
        alert = get_object_or_404(Alert, pk=request.POST.get("alert_id"))
        access.require_department(request.user, alert.department)
        alert.resolved = request.POST.get("action") == "resolve"
        alert.save()
        messages.success(request, f"Alert {'resolved' if alert.resolved else 'reopened'}: {alert.title}")
        return redirect(request.get_full_path())

    qs = Alert.objects.filter(department__in=allowed)
    dept, level, status = request.GET.get("dept", ""), request.GET.get("level", ""), request.GET.get("status", "open")
    if dept:
        qs = qs.filter(department=dept)
    if level:
        qs = qs.filter(level=level)
    if status == "open":
        qs = qs.filter(resolved=False)
    elif status == "resolved":
        qs = qs.filter(resolved=True)
    items = sorted(qs, key=lambda a: (a.resolved, a.level_rank, -a.created_at.timestamp()))
    counts = {lvl: Alert.objects.filter(resolved=False, level=lvl, department__in=allowed).count() for lvl in ("High", "Medium", "Low")}
    return render(request, "core/alerts.html", {"alerts": items, "f_dept": dept, "f_level": level, "f_status": status,
                                                "counts": counts, "departments": {k: DEPARTMENTS[k] for k in allowed}})


# ------------------------------------------------------------------------------- email alerts outbox
@login_required
def emails(request):
    allowed = access.allowed_departments(request.user)
    qs = EmailNotification.objects.filter(department__in=allowed)
    if not access.is_admin(request.user):
        qs = qs.filter(to_user=request.user)
    return render(request, "core/emails.html", {"emails": qs[:200], "email_enabled": email_enabled(),
                                                "sender": getattr(settings, "ES_EMAIL_FROM", "")})


# ------------------------------------------------------------------------------- reports
def _summary_for(user):
    allowed = access.allowed_departments(user)
    results = _visible_results(user)
    return build_summary(results, Alert.objects.filter(resolved=False, department__in=allowed),
                         risk_trend(allowed), _cross_analysis(results))


@login_required
def reports(request):
    results = _visible_results(request.user)
    rows = [{"key": k, **DEPARTMENTS[k], "result": r} for k, r in results.items()]
    return render(request, "core/reports.html", {"rows": rows, "summary": _summary_for(request.user)})


@login_required
def executive_pdf(request):
    summary = _summary_for(request.user)
    if summary.get("empty"):
        messages.error(request, "There is no analysed data to summarise yet.")
        return redirect("reports")
    pdf = build_pdf(summary)
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="EnterpriseScope_Executive_Summary_{timezone.localdate():%Y%m%d}.pdf"'
    return resp


@login_required
def report_print(request, dept):
    meta = _dept_or_404(dept)
    access.require_department(request.user, dept)
    result = active_results()[dept]
    if not result:
        messages.error(request, f"No analysed {meta['short']} dataset yet.")
        return redirect("reports")
    return render(request, "core/report_print.html", {
        "dept": dept, "meta": meta, "result": result, "data": result.data,
        "alerts": Alert.objects.filter(department=dept, resolved=False), "generated": timezone.now(), "user": request.user})


@login_required
def report_export(request, dept):
    _dept_or_404(dept)
    access.require_department(request.user, dept)
    result = active_results()[dept]
    if not result or not result.export_file:
        raise Http404("No results to export")
    stamp = timezone.localdate().strftime("%Y%m%d")
    return FileResponse(result.export_file.open("rb"), as_attachment=True, filename=f"EnterpriseScope_{dept}_results_{stamp}.csv")
