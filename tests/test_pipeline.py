import os
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app import create_app
from database.db import get_dashboard_analytics


class BuildSureCompleteM1M4TestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmpdir, "test_buildsure_m1_m4.db")
        self.app = create_app(db_path=self.db_path)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        for root, dirs, files in os.walk(self.tmpdir, topdown=False):
            for name in files:
                try:
                    os.remove(os.path.join(root, name))
                except OSError:
                    pass
            for name in dirs:
                try:
                    os.rmdir(os.path.join(root, name))
                except OSError:
                    pass

    def test_full_m1_to_m4_pipeline_and_reporting(self):
        sample_img = os.path.join(PROJECT_ROOT, "sample_images", "zone_b_missing_ppe_excavation.jpg")
        self.assertTrue(os.path.exists(sample_img), "Sample image must exist")

        with open(sample_img, "rb") as fh:
            resp = self.client.post(
                "/api/analyze",
                data={
                    "project_id": "1",
                    "site_zone": "Zone B - Excavation & Trench",
                    "image": (fh, "zone_b_missing_ppe_excavation.jpg"),
                },
                content_type="multipart/form-data",
            )
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertTrue(payload["success"])
        a = payload["assessment"]
        self.assertIn("compliance_score", a)
        self.assertIn("insurance_risk_score", a)
        self.assertIn("incident_likelihood", a)
        self.assertIn("health_status", a)

        rep_resp = self.client.post(
            "/api/reports/generate",
            json={"report_type": "Executive Risk Summary"},
        )
        self.assertEqual(rep_resp.status_code, 200)
        rep_data = rep_resp.get_json()
        self.assertTrue(rep_data["success"])
        self.assertIn("BUILDSURE AI", rep_data["preview_text"])

        dl_resp = self.client.get(rep_data["download_url"])
        self.assertEqual(dl_resp.status_code, 200)

        analytics = get_dashboard_analytics(self.db_path)
        self.assertEqual(analytics["kpis"]["total_assessments"], 1)
        self.assertTrue(len(analytics["compliance_checks"]) >= 5)
        self.assertEqual(len(analytics["insurance_assessments"]), 1)


if __name__ == "__main__":
    unittest.main()
