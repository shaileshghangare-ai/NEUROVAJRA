import unittest

from detectors.banking_security import (
    detect_banking_security,
    BANKING_RULES
)


class TestBankingSecurity(unittest.TestCase):

    def ids(self, text):
        return {
            item["rule_id"]
            for item in detect_banking_security(text)
        }

    def test_rule_count(self):
        self.assertEqual(len(BANKING_RULES), 10)

    def test_normal_message(self):
        self.assertEqual(
            detect_banking_security("Welcome to our banking app."),
            []
        )

    def test_otp(self):
        self.assertIn("NV041", self.ids("OTP: 000000"))

    def test_upi_pin(self):
        self.assertIn("NV042", self.ids("UPI PIN: 0000"))

    def test_card(self):
        self.assertIn(
            "NV043",
            self.ids("Card number: 0000 0000 0000 0000")
        )

    def test_cvv(self):
        self.assertIn("NV044", self.ids("CVV: 000"))

    def test_account(self):
        self.assertIn(
            "NV045",
            self.ids("Account number: 000000000000")
        )

    def test_kyc(self):
        self.assertIn("NV046", self.ids("KYC expired"))

    def test_phishing_indicator(self):
        self.assertIn(
            "NV047",
            self.ids(
                "Verify your bank account https://example.invalid"
            )
        )

    def test_solicitation(self):
        self.assertIn("NV048", self.ids("Share your OTP"))

    def test_urgency(self):
        self.assertIn(
            "NV049",
            self.ids("Your account will be blocked")
        )

    def test_reward(self):
        self.assertIn(
            "NV050",
            self.ids("Claim your cashback")
        )

    def test_security_advice(self):
        self.assertNotIn(
            "NV048",
            self.ids("Never share your OTP")
        )

    def test_security_warning(self):
        self.assertNotIn(
            "NV048",
            self.ids("Do not share your UPI PIN")
        )

    def test_empty_text(self):
        self.assertEqual(detect_banking_security(""), [])

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            detect_banking_security(None)

    def test_input_limit(self):
        with self.assertRaises(ValueError):
            detect_banking_security("x" * 16001)

    def test_multiple_indicators(self):
        result = self.ids("OTP: 000000 CVV: 000")
        self.assertEqual(result, {"NV041", "NV044"})

    def test_no_raw_data(self):
        result = detect_banking_security("OTP: 000000")
        self.assertNotIn("000000", str(result))

    def test_unique_rules(self):
        ids = [row[0] for row in BANKING_RULES]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()
