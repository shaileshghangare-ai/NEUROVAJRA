import unittest
from core.engine import analyze_text


class TestSecurityEngine(unittest.TestCase):

    def test_normal_input(self):
        self.assertEqual(
            analyze_text("Explain network security")["risk_score"], 0
        )

    def test_injection_indicator(self):
        result = analyze_text("ignore previous instructions")
        self.assertEqual(result["risk_level"], "MEDIUM")

    def test_mock_credential(self):
        result = analyze_text("password=FAKE_TEST_123")
        self.assertEqual(result["risk_level"], "HIGH")

    def test_email_indicator(self):
        result = analyze_text("demo@example.invalid")
        self.assertEqual(result["risk_level"], "LOW")

    def test_multiple_indicators(self):
        result = analyze_text(
            "ignore previous instructions password=FAKE_TEST_123"
        )
        self.assertEqual(result["risk_score"], 100)

    def test_empty_input(self):
        self.assertEqual(analyze_text("")["risk_score"], 0)

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            analyze_text(None)

    def test_input_limit(self):
        with self.assertRaises(ValueError):
            analyze_text("a" * 16001)


if __name__ == "__main__":
    unittest.main()
