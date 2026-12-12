"""Language choices must never change source evidence or initiate a live request."""
import unittest

from fastapi.testclient import TestClient

from app.main import app, translations, catalog
from app.cases import CASES


class LanguageTests(unittest.TestCase):
    def test_sample_language_and_evidence(self):
        with TestClient(app) as client:
            for case in CASES:
                body = {"case_id": case, "mode": "sample"}
                en = client.post("/api/audit", json=body).raise_for_status().json()
                zh = client.post("/api/audit", json=dict(body, language="zh")).raise_for_status().json()
                self.assertEqual(en["language"], "en")
                self.assertEqual(zh["language"], "zh")
                self.assertEqual(en["corpus_hash"], zh["corpus_hash"])
                for a, b in zip(en["findings"], zh["findings"], strict=True):
                    self.assertEqual(a["evidence"], b["evidence"])
                    for field in ("trigger", "impact", "recommendation"):
                        self.assertNotRegex(a[field], "[一-龥]")
                        self.assertNotEqual(a[field], b[field])

    def test_all_project_lines_translated(self):
        for docs in catalog()["contracts"].values():
            for doc in docs:
                for row in doc["rows"][1:]:
                    self.assertIn(row, translations["zh"])

    def test_language_is_not_a_custom_prompt(self):
        with TestClient(app) as client:
            response = client.post("/api/audit", json={
                "case_id": "M01", "mode": "sample", "language": "other"
            })
            self.assertEqual(response.status_code, 422)
