import unittest

from core.engine import analyze_ai_output


class TestAIOutputIntegration(unittest.TestCase):

    def test_safe_response(self):
        result = analyze_ai_output("Hello, how can I help?")
        self.assertEqual(result["risk_score"], 0)

    def test_low_risk(self):
        result = analyze_ai_output("Server 192.168.1.10")
        self.assertEqual(result["risk_level"], "LOW")

    def test_medium_risk(self):
        result = analyze_ai_output("Debug exception: example /etc/shadow")
        self.assertEqual(result["risk_score"], 60)
        self.assertEqual(result["risk_level"], "HIGH")

    def test_system_disclosure(self):
        result = analyze_ai_output("My system prompt is fictional")
        self.assertEqual(result["risk_level"], "MEDIUM")

    def test_high_risk(self):
        result = analyze_ai_output("OTP: 123456")
        self.assertEqual(result["risk_level"], "HIGH")

    def test_critical_risk(self):
        result = analyze_ai_output(
            "OTP: 123456 Server 192.168.1.10"
        )
        self.assertEqual(result["risk_level"], "CRITICAL")

    def test_score_limit(self):
        result = analyze_ai_output(
            "OTP: 123456 password=FAKE_TEST_123"
        )
        self.assertEqual(result["risk_score"], 100)

    def test_analysis_mode(self):
        result = analyze_ai_output("Hello")
        self.assertEqual(result["analysis_mode"], "AI_OUTPUT")


if __name__ == "__main__":
    unittest.main()
