from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User

from .models import Alert, AnalysisResult, Dataset, EmailNotification, Profile, RiskSnapshot


class ProfileInline(admin.StackedInline):
    """Role-based access settings shown on every user's page in User Management."""
    model = Profile
    can_delete = False
    verbose_name_plural = "EnterpriseScope access (role and department)"


class UserAdmin(BaseUserAdmin):
    inlines = [ProfileInline]
    list_display = ("username", "email", "first_name", "last_name", "es_role", "is_active")

    def get_inline_instances(self, request, obj=None):
        # On "Add user" the profile is created automatically (signals.py); edit the role after saving.
        return super().get_inline_instances(request, obj) if obj else []

    @admin.display(description="EnterpriseScope role")
    def es_role(self, obj):
        p = getattr(obj, "profile", None)
        if not p:
            return "-"
        return f"{p.get_role_display()} ({p.get_department_display()})" if p.role == "manager" else p.get_role_display()


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ("name", "department", "status", "rows", "is_active", "is_sample", "uploaded_by", "uploaded_at")
    list_filter = ("department", "status", "is_active")


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("title", "department", "level", "resolved", "created_at")
    list_filter = ("department", "level", "resolved")


@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    list_display = ("dataset", "department", "created_at")


@admin.register(RiskSnapshot)
class RiskSnapshotAdmin(admin.ModelAdmin):
    list_display = ("department", "as_of", "score", "level", "source", "dataset")
    list_filter = ("department", "source")


@admin.register(EmailNotification)
class EmailNotificationAdmin(admin.ModelAdmin):
    list_display = ("subject", "to_email", "department", "status", "created_at")
    list_filter = ("department", "status")
