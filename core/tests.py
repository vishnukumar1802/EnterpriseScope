import shutil
import tempfile
from pathlib import Path

import pandas as pd
from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from core.analytics.common import forecast_monthly
from core.analytics.engine import run as run_engine
from core.analytics.preprocess import DataValidationError, clean
from core.models import Alert, AnalysisResult, Dataset
from core.views import _cross_department_insights


class PreprocessTests(TestCase):
    def _sample_hr_df(self, n=35):
        return pd.DataFrame({
            "Employee ID": list(range(1, n + 1)),
            "Age": [28 + (i % 20) for i in range(n)],
            "Dept": ["Sales" if i % 2 == 0 else "R&D" for i in range(n)],
            "OverTime": ["Yes" if i % 3 == 0 else "No" for i in range(n)],
            "JobSatisfaction": [((i % 4) + 1) for i in range(n)],
            "Salary": [40000 + i * 500 for i in range(n)],
            "Tenure": [1 + (i % 10) for i in range(n)],
            "Left": ["Yes" if i % 5 == 0 else "No" for i in range(n)],
        })

    def test_alias_mapping_dedup_and_imputation(self):
        df = self._sample_hr_df(35)
        df.loc[5, "Salary"] = None
        df = pd.concat([df, df.iloc[[0]]], ignore_index=True)  # add 1 duplicate ID

        cleaned, report = clean(df, "hr")
        self.assertEqual(report["rows_in"], 36)
        self.assertEqual(report["duplicates_removed"], 1)
        self.assertEqual(report["missing_filled"], 1)
        self.assertEqual(report["rows_out"], 35)
        self.assertIn("MonthlyIncome", cleaned.columns)
        self.assertIn("Attrition", cleaned.columns)
        self.assertTrue(any("Salary → MonthlyIncome" in m for m in report["columns_mapped"]))

    def test_missing_required_columns_raises(self):
        df = pd.DataFrame({"Age": [30] * 35, "Department": ["Sales"] * 35})
        with self.assertRaises(DataValidationError) as ctx:
            clean(df, "hr")
        self.assertIn("missing required column", str(ctx.exception).lower())

    def test_too_few_rows_raises(self):
        df = self._sample_hr_df(15)
        with self.assertRaises(DataValidationError) as ctx:
            clean(df, "hr")
        self.assertIn("at least 30", str(ctx.exception))


class AnalyticsEngineTests(TestCase):
    def test_forecast_monthly_includes_confidence_bounds(self):
        idx = pd.date_range("2025-01-01", periods=12, freq="MS")
        series = pd.Series([100 + i * 10 + (5 if i % 2 else -5) for i in range(12)], index=idx)
        fc = forecast_monthly(series, horizon=3)
        self.assertEqual(len(fc["future"]), 3)
        self.assertEqual(len(fc["future_upper"]), 3)
        self.assertEqual(len(fc["future_lower"]), 3)
        for lo, mid, hi in zip(fc["future_lower"], fc["future"], fc["future_upper"]):
            self.assertLessEqual(lo, mid)
            self.assertLessEqual(mid, hi)

    def test_all_sample_datasets_run_cleanly(self):
        sample_map = {
            "hr": "hr_employees.csv",
            "finance": "finance_transactions.csv",
            "sales": "sales_orders.csv",
            "inventory": "inventory_stock.csv",
        }
        for dept, filename in sample_map.items():
            path = Path(settings.SAMPLE_DATA_DIR) / filename
            if not path.exists():
                continue
            result, report, export_df = run_engine(str(path), dept)
            self.assertIn("risk", result)
            self.assertIn("kpis", result)
            self.assertIn("insights", result)
            self.assertIn("alerts", result)
            self.assertGreaterEqual(report["rows_out"], 30)
            self.assertFalse(export_df.empty)


class WebWorkflowTests(TestCase):
    def setUp(self):
        self.tmp_media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.tmp_media)
        self.override.enable()
        self.user = User.objects.create_user(username="tester", password="TestPassword@123")

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.tmp_media, ignore_errors=True)

    def test_login_required_redirects(self):
        for name in ("overview", "datasets", "alerts", "reports"):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302)
            self.assertIn("/login/", resp.url)

    def test_offline_vendor_assets_in_templates(self):
        login_resp = self.client.get(reverse("login"))
        self.assertEqual(login_resp.status_code, 200)
        self.assertContains(login_resp, "core/vendor/bootstrap.min.css")
        self.assertNotContains(login_resp, "cdn.jsdelivr.net")

        self.client.force_login(self.user)
        ov_resp = self.client.get(reverse("overview"))
        self.assertEqual(ov_resp.status_code, 200)
        self.assertContains(ov_resp, "core/vendor/chart.umd.min.js")
        self.assertNotContains(ov_resp, "cdn.jsdelivr.net")

    def test_upload_valid_and_invalid_dataset_and_alert_toggle(self):
        self.client.force_login(self.user)
        hr_path = Path(settings.SAMPLE_DATA_DIR) / "hr_employees.csv"
        with open(hr_path, "rb") as fh:
            upload = SimpleUploadedFile("hr_test.csv", fh.read(), content_type="text/csv")

        resp = self.client.post(reverse("datasets"), {
            "department": "hr",
            "name": "HR Test Upload",
            "file": upload,
        })
        self.assertEqual(resp.status_code, 302)
        ds = Dataset.objects.get(name="HR Test Upload")
        self.assertEqual(ds.status, "analysed")
        self.assertTrue(ds.is_active)
        self.assertTrue(hasattr(ds, "result"))

        # Reject unsupported extension
        bad_file = SimpleUploadedFile("notes.txt", b"hello", content_type="text/plain")
        resp_bad = self.client.post(reverse("datasets"), {
            "department": "hr",
            "name": "Bad File",
            "file": bad_file,
        })
        self.assertEqual(resp_bad.status_code, 200)
        self.assertFalse(Dataset.objects.filter(name="Bad File").exists())

        # Toggle alert resolve/reopen if any alerts were created
        alert = Alert.objects.first()
        if alert:
            self.client.post(reverse("alerts"), {"alert_id": alert.pk, "action": "resolve"})
            alert.refresh_from_db()
            self.assertTrue(alert.resolved)
            self.client.post(reverse("alerts"), {"alert_id": alert.pk, "action": "reopen"})
            alert.refresh_from_db()
            self.assertFalse(alert.resolved)

    def _upload(self, dept, filename, client=None):
        client = client or self.client
        with open(Path(settings.SAMPLE_DATA_DIR) / filename, "rb") as fh:
            client.post(reverse("datasets"), {"department": dept, "name": f"{dept} test",
                                              "file": SimpleUploadedFile(filename, fh.read(), content_type="text/csv")})
        return Dataset.objects.get(name=f"{dept} test")

    def test_quality_score_explanations_and_whatif(self):
        self.client.force_login(self.user)
        ds = self._upload("hr", "hr_employees.csv")
        q = ds.report["quality"]
        self.assertTrue(0 <= q["score"] <= 100)
        self.assertIn(q["grade"], "ABCD")
        row = ds.result.data["table"][0]
        self.assertTrue(row["why"]["factors"])                       # SHAP explanation stored
        self.assertTrue(ds.result.model_file)                        # model saved for the simulator
        emp = self.client.get(reverse("api_hr_employee", args=[row["id"]])).json()
        self.assertIn("values", emp)
        resp = self.client.post(reverse("api_hr_policy"), '{"overtime_cut_pct": 100}', content_type="application/json").json()
        self.assertLessEqual(resp["after"]["expected_leavers"], resp["before"]["expected_leavers"])

    def test_role_based_access_and_trend(self):
        self.client.force_login(self.user)
        self._upload("finance", "finance_transactions.csv")
        self.assertGreater(Dataset.objects.get(name="finance test").snapshots.count(), 1)   # risk history built
        head = User.objects.create_user(username="hr_only", password="TestPassword@123")
        head.profile.role, head.profile.department = "manager", "hr"
        head.profile.save()
        other = self.client_class()
        other.force_login(head)
        self.assertEqual(other.get(reverse("department", args=["finance"])).status_code, 403)
        self.assertEqual(other.get(reverse("department", args=["hr"])).status_code, 200)

    def test_executive_summary_pdf(self):
        self.client.force_login(self.user)
        self._upload("sales", "sales_orders.csv")
        resp = self.client.get(reverse("executive_pdf"))
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.content.startswith(b"%PDF"))

    def test_cross_department_insights_helper(self):
        class DummyResult:
            def __init__(self, data):
                self.data = data

        results = {
            "hr": DummyResult({"risk": {"counts": {"High": 5}}}),
            "sales": DummyResult({
                "alerts": [{"level": "High"}],
                "charts": {"forecast": {"trend_per_month": -100.0, "next_value": 500, "last_value": 450}},
            }),
            "finance": DummyResult({"charts": {"forecast": {"trend_per_month": 250.0}}}),
            "inventory": DummyResult({"risk": {"counts": {"High": 2}}}),
        }
        cross = _cross_department_insights(results)
        self.assertEqual(len(cross), 3)
        self.assertTrue(all(tag == "Cross-Dept" for tag, _ in cross))
