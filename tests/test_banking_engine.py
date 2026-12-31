import unittest

from core.banking_engine import analyze_banking


class TestBankingEngine(unittest.TestCase):

    def test_normal_message(self):
        result = analyze_banking("Welcome to our banking app.")
        self.assertEqual(result["risk_score"], 0)

    def test_banking_mode(self):
        result = analyze_banking("Hello")
        self.assertEqual(result["analysis_mode"], "BANKING")

    def test_medium_risk(self):
        result = analyze_banking("KYC expired")
        self.assertEqual(result["risk_level"], "MEDIUM")

    def test_high_risk(self):
        result = analyze_banking("OTP: 000000")
        self.assertEqual(result["risk_level"], "HIGH")

    def test_critical_risk(self):
        result = analyze_banking("UPI PIN: 0000")
        self.assertEqual(result["risk_level"], "CRITICAL")

    def test_score_limit(self):
        result = analyze_banking("OTP: 000000 CVV: 000")
        self.assertEqual(result["risk_score"], 100)

    def test_exposure_flag(self):
        result = analyze_banking("CVV: 000")
        self.assertTrue(result["possible_data_exposure"])

    def test_suspicious_message(self):
        result = analyze_banking("KYC expired")
        self.assertTrue(result["suspicious_message"])

    def test_review_required(self):
        result = analyze_banking("Share your OTP")
        self.assertTrue(result["review_required"])

    def test_transaction_disabled(self):
        result = analyze_banking("Hello")
        self.assertFalse(result["transaction_execution"])

    def test_simulation(self):
        result = analyze_banking("Hello")
        self.assertTrue(result["simulation_only"])

    def test_no_raw_otp(self):
        result = analyze_banking("OTP: 000000")
        self.assertNotIn("000000", str(result))

    def test_recommendation(self):
        result = analyze_banking("KYC expired")
        self.assertTrue(result["recommendation"])

    def test_empty_input(self):
        result = analyze_banking("")
        self.assertEqual(result["findings_count"], 0)

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            analyze_banking(None)

    def test_input_limit(self):
        with self.assertRaises(ValueError):
            analyze_banking("A" * 16001)

    def test_security_advice(self):
        result = analyze_banking("Never share your OTP")
        self.assertEqual(result["risk_score"], 0)

    def test_combined_risk(self):
        result = analyze_banking(
            "KYC expired. Account will be blocked."
        )
        self.assertEqual(result["risk_score"], 70)

    def test_multiple_findings(self):
        result = analyze_banking(
            "OTP: 000000 UPI PIN: 0000"
        )
        self.assertEqual(result["findings_count"], 2)

    def test_disclaimer(self):
        result = analyze_banking("Hello")
        self.assertIn("disclaimer", result)


if __name__ == "__main__":
    unittest.main()
