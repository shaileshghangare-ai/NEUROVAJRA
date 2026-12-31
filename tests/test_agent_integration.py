import unittest
import json
import csv
import io

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import redirect_stdout

from cli import main
from core.engine import analyze_by_mode
from core.agent_engine import analyze_agent_json
from core.owasp_mapping import map_rule
from core.audit_logger import audit_analysis
from core.audit_history import load_history
from reports.generator import generate_reports
from reports.pdf_report import generate_pdf


class TestAgentIntegration(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

        self.config = {
            "tool": "calculator",
            "permissions": ["calculate", "search"],
            "human_approved": False,
            "sensitive_access": False,
            "external_transfer": False,
            "destructive": False,
            "autonomous": True,
            "audit_enabled": True
        }

        self.text = json.dumps(self.config)

    def analyze(self):
        return analyze_by_mode(self.text, "AI_AGENT")

    def test_agent_mode(self):
        self.assertEqual(
            self.analyze()["analysis_mode"], "AI_AGENT"
        )

    def test_agent_score(self):
        self.assertEqual(self.analyze()["risk_score"], 100)

    def test_agent_findings(self):
        self.assertEqual(len(self.analyze()["findings"]), 3)

    def test_owasp_mapping(self):
        for item in self.analyze()["findings"]:
            self.assertEqual(
                item["owasp_id"], "LLM03:2026"
            )

    def test_manual_review(self):
        self.assertEqual(
            map_rule("NV040")["owasp_category"],
            "Manual Review"
        )

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            analyze_agent_json("{invalid}")

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            analyze_agent_json(
                '{"tool":"calculator","tool":"unknown"}'
            )

    def test_input_limit(self):
        with self.assertRaises(ValueError):
            analyze_agent_json("x" * 16001)

    def test_execution_disabled(self):
        self.assertFalse(
            self.analyze()["execution_enabled"]
        )

    def test_cli_mode(self):
        output = io.StringIO()

        with patch("sys.stdin", io.StringIO(self.text)):
            with redirect_stdout(output):
                code = main(["--mode", "AI_AGENT", "--json"])

        self.assertEqual(code, 0)

        result = json.loads(output.getvalue())
        self.assertEqual(result["risk_score"], 100)

    def test_json_export(self):
        paths = generate_reports(
            self.text, self.folder, mode="AI_AGENT"
        )
        report = json.loads(
            Path(paths["json"]).read_text(encoding="utf-8")
        )
        self.assertEqual(report["analysis_mode"], "AI_AGENT")
        self.assertEqual(report["risk_score"], 100)

    def test_csv_export(self):
        paths = generate_reports(
            self.text, self.folder, mode="AI_AGENT"
        )
        with open(paths["csv"], encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))

        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["analysis_mode"], "AI_AGENT")

    def test_pdf_export(self):
        path = generate_pdf(
            self.text, self.folder, mode="AI_AGENT"
        )
        self.assertTrue(
            Path(path).read_bytes().startswith(b"%PDF-")
        )

    def test_audit_history(self):
        path = self.folder / "audit.jsonl"

        audit_analysis(
            self.text, path, mode="AI_AGENT"
        )

        rows = load_history(path)
        self.assertEqual(rows[0]["analysis_mode"], "AI_AGENT")
        self.assertEqual(rows[0]["risk_score"], 100)

    def test_audit_privacy(self):
        path = self.folder / "audit.jsonl"

        audit_analysis(
            self.text, path, mode="AI_AGENT"
        )

        content = path.read_text(encoding="utf-8")
        self.assertNotIn("calculator", content)
        self.assertNotIn("human_approved", content)


if __name__ == "__main__":
    unittest.main()
