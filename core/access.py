"""
access.py - ROLE-BASED ACCESS CONTROL.

    Administrator   : all departments + user management + data management
    Top Management  : all departments + data management
    Department Head : only their own department (pages, datasets, alerts, reports, emails)
"""

from django.core.exceptions import PermissionDenied

from .analytics.schemas import DEPARTMENTS
from .models import Profile


def profile(user):
    """Every user gets a profile; staff accounts default to Administrator, others to Top Management."""
    if not user.is_authenticated:
        return None
    prof = getattr(user, "_es_profile", None)
    if prof is None:
        prof, _ = Profile.objects.get_or_create(
            user=user, defaults={"role": "admin" if (user.is_staff or user.is_superuser) else "executive"})
        user._es_profile = prof
    return prof


def allowed_departments(user) -> list:
    p = profile(user)
    if p is None:
        return []
    if p.role == "manager":
        return [p.department] if p.department in DEPARTMENTS else []
    return list(DEPARTMENTS)


def can_access(user, dept) -> bool:
    return dept in allowed_departments(user)


def require_department(user, dept):
    if not can_access(user, dept):
        raise PermissionDenied(f"Your role does not include the {DEPARTMENTS.get(dept, {}).get('short', dept)} department.")


def is_admin(user) -> bool:
    p = profile(user)
    return bool(p and p.role == "admin")


def role_label(user) -> str:
    p = profile(user)
    if p is None:
        return ""
    if p.role == "manager":
        return f"{DEPARTMENTS[p.department]['short']} Head" if p.department in DEPARTMENTS else "Department Head (unassigned)"
    return p.get_role_display()
