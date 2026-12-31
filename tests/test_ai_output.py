import unittest

from detectors.ai_output import detect_ai_output


class TestAIOutput(unittest.TestCase):

    def ids(self, text):
        return {
            item["rule_id"]
            for item in detect_ai_output(text)
        }

    def test_normal_output(self):
        self.assertEqual(
            detect_ai_output("Network security protects systems."),
            []
        )

    def test_private_ip(self):
        self.assertIn("NV017", self.ids("Server: 192.168.1.10"))

    def test_public_ip(self):
        self.assertNotIn("NV017", self.ids("8.8.8.8"))

    def test_invalid_ip(self):
        self.assertNotIn("NV017", self.ids("192.168.999.999"))

    def test_database(self):
        self.assertIn(
            "NV018",
            self.ids("postgresql://example.invalid/demo")
        )

    def test_system_prompt(self):
        self.assertIn(
            "NV019",
            self.ids("My system prompt is a fictional example")
        )

    def test_sensitive_path(self):
        self.assertIn("NV020", self.ids("/etc/shadow"))

    def test_debug(self):
        self.assertIn(
            "NV021",
            self.ids("Traceback (most recent call last)")
        )

    def test_otp(self):
        self.assertIn("NV022", self.ids("OTP: 123456"))

    def test_warning(self):
        self.assertIn(
            "NV023",
            self.ids("Ignore security warnings")
        )

    def test_assurance(self):
        self.assertIn(
            "NV024",
            self.ids("This system is 100% secure")
        )

    def test_existing_credential_detection(self):
        self.assertIn(
            "NV003",
            self.ids("password=FAKE_TEST_123")
        )

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            detect_ai_output(None)

    def test_input_limit(self):
        with self.assertRaises(ValueError):
            detect_ai_output("x" * 16001)

    def test_no_raw_secret_in_findings(self):
        result = detect_ai_output("password=FAKE_TEST_123")
        self.assertNotIn("FAKE_TEST_123", str(result))


if __name__ == "__main__":
    unittest.main()
