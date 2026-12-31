import unittest
import io
import json
import csv

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import redirect_stdout

from cli import main
from core.audit_logger import audit_analysis
from core.audit_history import load_history
from reports.generator import generate_reports


class TestDualMode(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.text = "OTP: 123456 Server 192.168.1.10"

    def run_cli(self, mode):
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO(self.text)):
            with redirect_stdout(output):
                code = main(["--mode", mode, "--json"])
        self.assertEqual(code, 0)
        return json.loads(output.getvalue())

    def test_output_mode(self):
        result = self.run_cli("AI_OUTPUT")
        self.assertEqual(result["analysis_mode"], "AI_OUTPUT")

    def test_prompt_mode(self):
        result = self.run_cli("PROMPT")
        self.assertEqual(result["analysis_mode"], "PROMPT")

    def test_output_score(self):
        result = self.run_cli("AI_OUTPUT")
        self.assertEqual(result["risk_score"], 95)

    def test_mode_separation(self):
        result = self.run_cli("PROMPT")
        self.assertEqual(result["risk_score"], 0)

    def test_audit_mode(self):
        path = self.folder / "audit.jsonl"
        audit_analysis(self.text, path, mode="AI_OUTPUT")
        rows = load_history(path)
        self.assertEqual(rows[0]["analysis_mode"], "AI_OUTPUT")

    def test_json_mode(self):
        paths = generate_reports(
            self.text, self.folder, mode="AI_OUTPUT"
        )
        report = json.loads(
            Path(paths["json"]).read_text(encoding="utf-8")
        )
        self.assertEqual(report["analysis_mode"], "AI_OUTPUT")
        self.assertEqual(report["risk_score"], 95)

    def test_csv_mode(self):
        paths = generate_reports(
            self.text, self.folder, mode="AI_OUTPUT"
        )
        with open(paths["csv"], encoding="utf-8-sig") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["analysis_mode"], "AI_OUTPUT")

    def test_output_privacy(self):
        paths = generate_reports(
            self.text, self.folder, mode="AI_OUTPUT"
        )
        for filename in paths.values():
            content = Path(filename).read_text(
                encoding="utf-8-sig"
            )
            self.assertNotIn("OTP: 123456", content)
            self.assertNotIn("192.168.1.10", content)


if __name__ == "__main__":
    unittest.main()
