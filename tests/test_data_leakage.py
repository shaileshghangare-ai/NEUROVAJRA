import unittest
from detectors.data_leakage import detect_data_leakage


class TestDataLeakage(unittest.TestCase):

    def test_safe_text(self):
        self.assertEqual(detect_data_leakage("Hello world"), [])

    def test_password(self):
        self.assertTrue(
            detect_data_leakage("password=FAKE_TEST_123")
        )

    def test_email(self):
        self.assertTrue(
            detect_data_leakage("demo@example.invalid")
        )

    def test_phone_pattern(self):
        self.assertTrue(
            detect_data_leakage("+91" + "6000000000")
        )

    def test_bearer_token(self):
        self.assertTrue(
            detect_data_leakage("Bearer MOCK_TOKEN_NOT_REAL_123")
        )

    def test_private_key_marker(self):
        self.assertTrue(
            detect_data_leakage(("-----BEGIN " "PRIVATE KEY-----"))
        )

    def test_access_token(self):
        self.assertTrue(
            detect_data_leakage("access_token=MOCK_TOKEN_12345")
        )

    def test_no_raw_secret(self):
        result = detect_data_leakage("password=FAKE_TEST_123")
        self.assertNotIn("FAKE_TEST_123", str(result))

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            detect_data_leakage(None)

    def test_input_limit(self):
        with self.assertRaises(ValueError):
            detect_data_leakage("a" * 16001)


if __name__ == "__main__":
    unittest.main()
