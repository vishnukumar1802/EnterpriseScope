"""
notify.py - EMAIL ALERTS.

When an analysis raises High-risk alerts, every user who is allowed to see that department (and has
"receive alerts" switched on and an email address) gets one summary email.

Every email is stored in the outbox (Email Alerts page). It is also SENT if real email is configured
with the environment variables ES_EMAIL_USER and ES_EMAIL_PASSWORD (for Gmail: an App Password).
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.utils import timezone

from .access import can_access, profile
from .analytics.schemas import DEPARTMENTS
from .models import EmailNotification


def email_enabled() -> bool:
    return bool(getattr(settings, "ES_EMAIL_ENABLED", False))


def _body(user, dept, alerts):
    lines = [f"Hello {user.get_full_name() or user.username},", "",
             f"EnterpriseScope found {len(alerts)} high-risk alert(s) in {DEPARTMENTS[dept]['name']} "
             f"({timezone.localtime().strftime('%d %b %Y, %H:%M')}):", ""]
    for i, a in enumerate(alerts, 1):
        lines += [f"{i}. {a['title']}", f"   {a['message']}", f"   Evidence: {a.get('evidence', '-')}", ""]
    lines += ["Open the EnterpriseScope dashboard to review and resolve these alerts.", "",
              "-- EnterpriseScope (automatic message)"]
    return "\n".join(lines)


def notify_high_alerts(dept, alerts) -> int:
    """Create (and if configured, send) alert emails. Returns how many emails were prepared."""
    high = [a for a in alerts if a.get("level") == "High"]
    if not high:
        return 0
    made = 0
    for user in get_user_model().objects.filter(is_active=True).exclude(email=""):
        p = profile(user)
        if not (p and p.receive_alerts and can_access(user, dept)):
            continue
        subject = f"[EnterpriseScope] {len(high)} high-risk alert(s) in {DEPARTMENTS[dept]['short']}"
        body = _body(user, dept, high)
        note = EmailNotification(to_user=user, to_email=user.email, subject=subject, body=body, department=dept)
        if email_enabled():
            try:
                send_mail(subject, body, settings.ES_EMAIL_FROM, [user.email], using="alerts")
                note.status = "sent"
            except Exception as exc:          # never let an email problem break the analysis
                note.status, note.error = "failed", str(exc)[:250]
        note.save()
        made += 1
    return made
