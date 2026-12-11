"""
python manage.py setup_demo

One-time setup (Option A - preloaded sample data):
  * creates the demo users with their roles (see README.md for their login details)
  * loads the 4 sample datasets from sample_data/ and runs the AI analysis on each
    (this also builds the risk-trend history and the email-alert outbox)
Running it again resets the sample datasets (your own uploads are kept).
"""

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files import File
from django.core.management.base import BaseCommand

from core.analytics.schemas import SAMPLE_FILES
from core.models import Alert, Dataset, EmailNotification, Profile
from core.services import process_dataset

# username, password, first name, last name, role, department, email (example.com = demo addresses)
DEMO_USERS = [
    ("admin", "Admin@2026", "Project", "Admin", "admin", "", "admin@example.com"),
    ("manager", "Manager@2026", "Demo", "Manager", "executive", "", "ceo@example.com"),
    ("hr_head", "HrHead@2026", "Priya", "Raman", "manager", "hr", "hr.head@example.com"),
    ("finance_head", "Finance@2026", "Arjun", "Mehta", "manager", "finance", "finance.head@example.com"),
    ("sales_head", "SalesHead@2026", "Kavya", "Nair", "manager", "sales", "sales.head@example.com"),
    ("inventory_head", "Inventory@2026", "Rahul", "Das", "manager", "inventory", "inventory.head@example.com"),
]


class Command(BaseCommand):
    help = "Create demo users and load + analyse the sample datasets"

    def handle(self, *args, **options):
        for username, password, first, last, role, dept, email in DEMO_USERS:
            user, created = User.objects.get_or_create(username=username)
            if created:
                user.set_password(password)
            user.first_name, user.last_name = first, last
            user.email = user.email or email
            user.is_staff = user.is_superuser = role == "admin"
            user.save()
            Profile.objects.update_or_create(user=user, defaults={"role": role, "department": dept})
            self.stdout.write(f"{'Created' if created else 'Kept'} user '{username}' ({role}{' - ' + dept if dept else ''})")

        for ds in Dataset.objects.filter(is_sample=True):
            ds.file.delete(save=False)
            if hasattr(ds, "result"):
                ds.result.export_file.delete(save=False)
                ds.result.model_file.delete(save=False)
            ds.delete()
        Alert.objects.filter(dataset__isnull=True).delete()
        EmailNotification.objects.all().delete()

        admin = User.objects.get(username="admin")
        for dept, (name, filename) in SAMPLE_FILES.items():
            path = settings.SAMPLE_DATA_DIR / filename
            with open(path, "rb") as fh:
                ds = Dataset(name=name, department=dept, is_sample=True, uploaded_by=admin)
                ds.file.save(filename, File(fh), save=True)
            self.stdout.write(f"Analysing {dept} (with risk history)...")
            ok = process_dataset(ds)
            if ok:
                q = ds.report.get("quality", {})
                self.stdout.write(self.style.SUCCESS(f"{dept:<10} analysed: {ds.rows} rows, quality {q.get('score')}/100, "
                                                     f"risk {ds.result.risk_level} ({ds.result.risk_score}), "
                                                     f"{ds.alerts.count()} alerts, {ds.snapshots.count()} trend points"))
            else:
                self.stdout.write(self.style.ERROR(f"{dept:<10} FAILED: {ds.error}"))
        self.stdout.write(f"Email alerts prepared: {EmailNotification.objects.count()}")
        self.stdout.write(self.style.SUCCESS("Done. Start the server with:  python manage.py runserver"))
