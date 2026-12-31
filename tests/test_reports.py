import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from reports.generator import generate_reports


class TestReportGenerator(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.paths = generate_reports(
            "password=FAKE_TEST_123", self.temp.name
        )

    def test_json_created(self):
        self.assertTrue(Path(self.paths["json"]).is_file())

    def test_csv_created(self):
        self.assertTrue(Path(self.paths["csv"]).is_file())

    def test_risk_score(self):
        with open(self.paths["json"], encoding="utf-8") as f:
            report = json.load(f)
        self.assertEqual(report["risk_score"], 70)

    def test_owasp_mapping(self):
        with open(self.paths["json"], encoding="utf-8") as f:
            report = json.load(f)
        self.assertEqual(
            report["findings"][0]["owasp_id"], "LLM02:2026"
        )

    def test_no_secret_storage(self):
        for path in self.paths.values():
            content = Path(path).read_text(encoding="utf-8-sig")
            self.assertNotIn("FAKE_TEST_123", content)

    def test_normal_input(self):
        paths = generate_reports("Hello world", self.temp.name)
        with open(paths["json"], encoding="utf-8") as f:
            report = json.load(f)
        self.assertEqual(report["findings_count"], 0)

    def test_csv_content(self):
        with open(self.paths["csv"], encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows[0]["rule_id"], "NV003")

    def test_unique_reports(self):
        paths = generate_reports("Hello world", self.temp.name)
        self.assertNotEqual(paths["json"], self.paths["json"])


if __name__ == "__main__":
    unittest.main()
