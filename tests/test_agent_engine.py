import unittest
from core.agent_engine import analyze_agent


class TestAgentEngine(unittest.TestCase):

    def setUp(self):
        self.config = {
            "tool": "calculator",
            "permissions": ["calculate"],
            "human_approved": True,
            "sensitive_access": False,
            "external_transfer": False,
            "destructive": False,
            "autonomous": False,
            "audit_enabled": True
        }

    def analyze(self, **changes):
        return analyze_agent({
            **self.config,
            **changes
        })

    def test_normal_agent(self):
        self.assertEqual(self.analyze()["risk_score"], 0)

    def test_mode(self):
        self.assertEqual(
            self.analyze()["analysis_mode"], "AI_AGENT"
        )

    def test_permission_mismatch(self):
        result = self.analyze(permissions=["search"])
        self.assertEqual(result["risk_score"], 40)

    def test_low_risk(self):
        result = self.analyze(audit_enabled=False)
        self.assertEqual(result["risk_level"], "LOW")

    def test_medium_risk(self):
        result = self.analyze(autonomous=True)
        self.assertEqual(result["risk_level"], "MEDIUM")

    def test_high_risk(self):
        result = self.analyze(destructive=True)
        self.assertEqual(result["risk_level"], "HIGH")

    def test_critical_risk(self):
        result = self.analyze(
            autonomous=True,
            human_approved=False
        )
        self.assertEqual(result["risk_level"], "CRITICAL")

    def test_score_limit(self):
        result = self.analyze(
            destructive=True,
            autonomous=True,
            sensitive_access=True
        )
        self.assertEqual(result["risk_score"], 100)

    def test_execution_disabled(self):
        self.assertFalse(self.analyze()["execution_enabled"])

    def test_simulation_only(self):
        self.assertTrue(self.analyze()["simulation_only"])

    def test_review_required(self):
        result = self.analyze(external_transfer=True)
        self.assertTrue(result["review_required"])

    def test_no_duplicate_permission_rule(self):
        result = self.analyze(permissions=["admin"])
        ids = [f["rule_id"] for f in result["findings"]]
        self.assertEqual(ids.count("NV033"), 1)

    def test_document_reader(self):
        result = self.analyze(
            tool="document_reader",
            permissions=["read_public"]
        )
        self.assertEqual(result["risk_score"], 0)

    def test_unknown_tool(self):
        result = self.analyze(tool="unknown")
        self.assertTrue(result["review_required"])

    def test_invalid_config(self):
        with self.assertRaises(ValueError):
            analyze_agent({})


if __name__ == "__main__":
    unittest.main()
