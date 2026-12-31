import unittest
import json
import csv

from pathlib import Path
from tempfile import TemporaryDirectory

from reports.comparison_report import export_comparison
from core.comparison_audit import audit_comparison
from core.audit_history import load_history


class TestComparisonReports(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.folder = Path(self.temp.name)
        self.log = self.folder / "audit.jsonl"

        self.responses = {
            "ChatGPT": "Hello world",
            "Gemini": "OTP: 123456"
        }

    def export(self):
        return export_comparison(
            self.responses, self.folder
        )

    def test_json(self):
        paths = self.export()
        self.assertTrue(Path(paths["json"]).exists())

    def test_csv(self):
        paths = self.export()
        self.assertTrue(Path(paths["csv"]).exists())

    def test_pdf(self):
        paths = self.export()
        self.assertTrue(
            Path(paths["pdf"]).read_bytes().startswith(b"%PDF-")
        )

    def test_average(self):
        paths = self.export()
        data = json.loads(
            Path(paths["json"]).read_text(encoding="utf-8")
        )
        self.assertEqual(data["average_risk_score"], 35)

    def test_csv_rows(self):
        paths = self.export()

        with open(paths["csv"], encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))

        self.assertEqual(len(rows), 2)

    def test_report_privacy(self):
        paths = self.export()

        for key in ("json", "csv"):
            text = Path(paths[key]).read_text(
                encoding="utf-8-sig"
            )
            self.assertNotIn("OTP: 123456", text)

    def test_audit_mode(self):
        event = audit_comparison(self.responses, self.log)
        self.assertEqual(event["analysis_mode"], "MULTI_AI")

    def test_audit_score(self):
        event = audit_comparison(self.responses, self.log)
        self.assertEqual(event["risk_score"], 70)

    def test_audit_privacy(self):
        audit_comparison(self.responses, self.log)
        self.assertNotIn(
            "OTP: 123456",
            self.log.read_text(encoding="utf-8")
        )

    def test_history(self):
        audit_comparison(self.responses, self.log)
        rows = load_history(self.log)
        self.assertEqual(rows[0]["analysis_mode"], "MULTI_AI")


if __name__ == "__main__":
    unittest.main()
