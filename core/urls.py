from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(template_name="core/login.html", redirect_authenticated_user=True), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),

    path("", views.overview, name="overview"),
    path("analysis/<str:dept>/", views.department, name="department"),
    path("models/", views.model_performance, name="model_performance"),

    path("api/hr/employee/<str:emp_id>/", views.api_hr_employee, name="api_hr_employee"),
    path("api/hr/whatif/", views.api_hr_whatif, name="api_hr_whatif"),
    path("api/hr/policy/", views.api_hr_policy, name="api_hr_policy"),

    path("datasets/", views.datasets, name="datasets"),
    path("datasets/<int:pk>/", views.dataset_detail, name="dataset_detail"),
    path("datasets/<int:pk>/activate/", views.dataset_activate, name="dataset_activate"),
    path("datasets/<int:pk>/delete/", views.dataset_delete, name="dataset_delete"),
    path("datasets/template/<str:dept>/", views.sample_template, name="sample_template"),

    path("alerts/", views.alerts, name="alerts"),
    path("emails/", views.emails, name="emails"),

    path("reports/", views.reports, name="reports"),
    path("reports/executive-summary.pdf", views.executive_pdf, name="executive_pdf"),
    path("reports/<str:dept>/", views.report_print, name="report_print"),
    path("reports/<str:dept>/export/", views.report_export, name="report_export"),
]
