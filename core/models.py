"""
models.py - the DATABASE TABLES (SQLite).

  Dataset        : every uploaded / preloaded file + its cleaning report
  AnalysisResult : the AI output for a dataset (KPIs, charts, predictions) stored as JSON
  Alert          : problems the AI found (Risk & Alert Management module)
Users and login use Django's built-in User table (django.contrib.auth).
"""

from django.conf import settings
from django.db import models

DEPARTMENT_CHOICES = [("hr", "HR"), ("finance", "Finance"), ("sales", "Sales"), ("inventory", "Inventory")]
LEVEL_CHOICES = [("Low", "Low"), ("Medium", "Medium"), ("High", "High")]


class Dataset(models.Model):
    STATUS = [("processing", "Processing"), ("analysed", "Analysed"), ("failed", "Failed")]

    name = models.CharField(max_length=150)
    department = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES)
    file = models.FileField(upload_to="datasets/")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_sample = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False, help_text="The dataset currently shown for its department")
    status = models.CharField(max_length=20, choices=STATUS, default="processing")
    error = models.TextField(blank=True)
    rows = models.PositiveIntegerField(default=0)
    report = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.name} ({self.get_department_display()})"


class AnalysisResult(models.Model):
    dataset = models.OneToOneField(Dataset, on_delete=models.CASCADE, related_name="result")
    department = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES)
    created_at = models.DateTimeField(auto_now=True)
    data = models.JSONField(default=dict)
    export_file = models.FileField(upload_to="exports/", blank=True)
    model_file = models.FileField(upload_to="models/", blank=True,
                                  help_text="Saved ML model (used by the what-if simulator and live explanations)")

    @property
    def risk_score(self):
        return self.data.get("risk", {}).get("score", 0)

    @property
    def risk_level(self):
        return self.data.get("risk", {}).get("level", "Low")


class Alert(models.Model):
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="alerts")
    department = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES)
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    evidence = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ["resolved", "-created_at"]

    @property
    def level_rank(self):
        return {"High": 0, "Medium": 1, "Low": 2}[self.level]


class Profile(models.Model):
    """ROLE-BASED ACCESS: what each user is allowed to see.

    admin     - everything, including user management
    executive - every department (top management)
    manager   - only their own department (e.g. the HR head sees only HR)
    """
    ROLES = [("admin", "Administrator"), ("executive", "Top Management"), ("manager", "Department Head")]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLES, default="executive")
    department = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES, blank=True,
                                  help_text="Required for Department Heads")
    receive_alerts = models.BooleanField(default=True, help_text="Email this user when High-risk alerts are raised")

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"


class RiskSnapshot(models.Model):
    """RISK TREND: a department's risk score at a point in time.

    'live' snapshots are taken whenever a dataset is analysed; 'history' snapshots are produced by
    re-running the same analysis on the data as it stood at the end of earlier months (backtesting).
    """
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="snapshots")
    department = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES)
    as_of = models.DateField()
    score = models.FloatField()
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES)
    high_count = models.PositiveIntegerField(default=0)
    source = models.CharField(max_length=10, choices=[("live", "Live"), ("history", "History")], default="live")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["as_of"]


class EmailNotification(models.Model):
    """EMAIL ALERTS outbox: every alert email the system prepared, and whether it was actually sent."""
    STATUS = [("sent", "Sent"), ("saved", "Saved (email not configured)"), ("failed", "Failed")]

    to_user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    to_email = models.EmailField()
    subject = models.CharField(max_length=200)
    body = models.TextField()
    department = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS, default="saved")
    error = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
