"""Values every page needs (sidebar menu filtered by role, open alert count)."""

from . import access
from .analytics.schemas import DEPARTMENTS
from .models import Alert


def sidebar(request):
    if not request.user.is_authenticated:
        return {}
    allowed = access.allowed_departments(request.user)
    return {
        "nav_departments": [{"key": k, **DEPARTMENTS[k]} for k in allowed],
        "open_alert_count": Alert.objects.filter(resolved=False, department__in=allowed).count(),
        "high_alert_count": Alert.objects.filter(resolved=False, level="High", department__in=allowed).count(),
        "role_label": access.role_label(request.user),
        "is_es_admin": access.is_admin(request.user),
    }
