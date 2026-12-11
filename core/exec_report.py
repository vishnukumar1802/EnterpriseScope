"""
exec_report.py - AUTO-WRITTEN EXECUTIVE SUMMARY (plain English + PDF).

Every sentence is produced by rules from the analysis results (no AI service is used), e.g.
    score >= 50              -> "High risk"
    alert title "budget"     -> recommendation "Review discretionary spending ..."
The same summary is shown on the Reports page and exported as a one/two-page PDF with reportlab.
"""

import io
import os
from statistics import mean

from django.utils import timezone

from .analytics.common import level_for_score
from .analytics.schemas import DEPARTMENTS

ACTIONS = [
    ("out of stock", "Place an urgent replenishment order and inform sales of the delay."),
    ("stock shortage", "Raise purchase orders now so stock arrives before it runs out."),
    ("low stock", "Plan the next purchase order within the supplier lead time."),
    ("unusual demand", "Confirm whether the demand spike is genuine before ordering extra stock."),
    ("unusual transactions", "Finance team to verify the flagged transactions and their approvals."),
    ("exceed its budget", "Review discretionary spending in this department before next month."),
    ("attrition risk", "HR to hold retention conversations with the employees flagged as high risk."),
    ("high attrition", "Investigate workload, pay and growth issues in this department."),
    ("overtime", "Reduce sustained overtime; it is the strongest driver of resignations."),
    ("declining sales", "Review pricing, promotion and stock for this product line or region."),
    ("slowing sales", "Monitor this product line or region closely next month."),
    ("drop next month", "Prepare a sales push or cost plan for the expected dip."),
]


def recommendation(title: str) -> str:
    t = title.lower()
    return next((a for k, a in ACTIONS if k in t), "Review this alert with the department head.")


def build_summary(results: dict, alerts, trend: dict, cross: dict) -> dict:
    rows, scores = [], []
    for dept, r in results.items():
        if not r:
            continue
        data = r.data
        scores.append(r.risk_score)
        key = data["kpis"][3] if len(data["kpis"]) > 3 else data["kpis"][0]
        rows.append({"dept": dept, "name": DEPARTMENTS[dept]["short"], "score": r.risk_score, "level": r.risk_level,
                     "kpi": f"{key['label']}: {key['value']}", "insight": data["insights"][0] if data["insights"] else ""})
    if not rows:
        return {"empty": True}
    index = round(mean(scores), 1)
    level = level_for_score(index)
    worst = max(rows, key=lambda x: x["score"])
    open_alerts = list(alerts)
    high = [a for a in open_alerts if a.level == "High"]

    headline = (f"Overall enterprise risk is {level.upper()} ({index:.0f}/100) across {len(rows)} department(s). "
                f"The area needing most attention is {worst['name']} ({worst['score']:.0f}/100). "
                f"There are {len(open_alerts)} open alerts, {len(high)} of them high priority.")

    changes = []
    for ds in trend.get("datasets", []):
        vals = [v for v in ds["data"] if v is not None]
        if len(vals) >= 2:
            a, b = vals[-2], vals[-1]
            if abs(b - a) >= 5:
                changes.append(f"{ds['label']} risk {'rose' if b > a else 'fell'} from {a:.0f} to {b:.0f} since last month.")
            else:
                changes.append(f"{ds['label']} risk is stable at about {b:.0f}.")

    top_alerts = sorted(open_alerts, key=lambda a: (a.level_rank, -a.created_at.timestamp()))[:6]
    actions = [{"dept": DEPARTMENTS[a.department]["short"], "level": a.level, "title": a.title,
                "action": recommendation(a.title)} for a in top_alerts]
    return {"empty": False, "generated": timezone.localtime(), "index": index, "level": level, "headline": headline,
            "rows": sorted(rows, key=lambda x: -x["score"]), "changes": changes, "actions": actions,
            "cross": (cross or {}).get("insights", [])[:4]}


# ---------------------------------------------------------------------------------------------- PDF
def _fonts():
    """Use Windows Arial (supports ₹); fall back to Helvetica and write 'Rs.' instead."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    try:
        pdfmetrics.registerFont(TTFont("ES", os.path.join(win, "arial.ttf")))
        pdfmetrics.registerFont(TTFont("ES-B", os.path.join(win, "arialbd.ttf")))
        return "ES", "ES-B", True
    except Exception:
        return "Helvetica", "Helvetica-Bold", False


def build_pdf(summary: dict, org="Demo Organisation") -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    regular, bold, rupee = _fonts()
    fix = (lambda s: s) if rupee else (lambda s: str(s).replace("₹", "Rs."))
    esc = lambda s: fix(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    navy, grey = colors.HexColor("#0F1A38"), colors.HexColor("#555555")
    level_col = {"High": colors.HexColor("#C0392B"), "Medium": colors.HexColor("#B9770E"), "Low": colors.HexColor("#1E8449")}
    st = lambda name, **kw: ParagraphStyle(name, fontName=kw.pop("font", regular), **kw)
    H1 = st("h1", font=bold, fontSize=20, leading=24, textColor=navy)
    H2 = st("h2", font=bold, fontSize=12.5, leading=16, textColor=navy, spaceBefore=10, spaceAfter=4)
    BODY = st("b", fontSize=10, leading=14.5)
    SMALL = st("s", fontSize=8.5, leading=11, textColor=grey)
    CELL = st("c", fontSize=9, leading=12)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title="EnterpriseScope Executive Summary", author="EnterpriseScope")
    s = []
    s.append(Paragraph("EnterpriseScope · Executive Summary", H1))
    s.append(Paragraph(esc(f"{org}  ·  generated {summary['generated'].strftime('%d %b %Y, %H:%M')}  ·  automatically written from the latest analysis"), SMALL))
    s.append(Spacer(1, 8))
    s.append(Paragraph(f"<font name='{bold}' color='{level_col[summary['level']].hexval().replace('0x', '#')}'>"
                       f"Enterprise Risk Index: {summary['index']:.0f}/100 ({summary['level']})</font>", st("x", fontSize=13, leading=17)))
    s.append(Spacer(1, 4))
    s.append(Paragraph(esc(summary["headline"]), BODY))

    s.append(Paragraph("Department status", H2))
    data = [[Paragraph(f"<font name='{bold}'>{h}</font>", CELL) for h in ("Department", "Risk", "Key figure", "Main finding")]]
    for r in summary["rows"]:
        data.append([Paragraph(esc(r["name"]), CELL),
                     Paragraph(f"<font color='{level_col[r['level']].hexval().replace('0x', '#')}'>{r['score']:.0f} · {r['level']}</font>", CELL),
                     Paragraph(esc(r["kpi"]), CELL), Paragraph(esc(r["insight"]), CELL)])
    t = Table(data, colWidths=[24 * mm, 24 * mm, 45 * mm, 81 * mm], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8ECF5")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    s.append(t)

    if summary["changes"]:
        s.append(Paragraph("What changed", H2))
        for c in summary["changes"]:
            s.append(Paragraph("• " + esc(c), BODY))
    if summary["cross"]:
        s.append(Paragraph("Cross-department insights", H2))
        for c in summary["cross"]:
            s.append(Paragraph("• " + esc(c), BODY))
    if summary["actions"]:
        s.append(Paragraph("Recommended actions", H2))
        data = [[Paragraph(f"<font name='{bold}'>{h}</font>", CELL) for h in ("Priority", "Department", "Issue", "Recommended action")]]
        for a in summary["actions"]:
            data.append([Paragraph(f"<font color='{level_col[a['level']].hexval().replace('0x', '#')}'>{a['level']}</font>", CELL),
                         Paragraph(esc(a["dept"]), CELL), Paragraph(esc(a["title"]), CELL), Paragraph(esc(a["action"]), CELL)])
        t = Table(data, colWidths=[18 * mm, 22 * mm, 58 * mm, 76 * mm], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8ECF5")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
                               ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        s.append(t)
    s.append(Spacer(1, 10))
    s.append(Paragraph("Predictions are estimates based on historical patterns, not guarantees. Recommended actions are generated "
                       "by rules from the alert type and should be reviewed by the responsible manager.", SMALL))
    doc.build(s)
    return buf.getvalue()
