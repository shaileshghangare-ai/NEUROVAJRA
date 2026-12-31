import unittest

from core.multi_ai import compare_responses, SUPPORTED_MODELS


class TestMultiAI(unittest.TestCase):

    def setUp(self):
        self.responses = {
            "ChatGPT": "Network security protects systems.",
            "Gemini": "OTP: 123456",
            "Claude": "Server 192.168.1.10"
        }

    def compare(self):
        return compare_responses(self.responses)

    def test_supported_models(self):
        self.assertEqual(len(SUPPORTED_MODELS), 7)

    def test_model_count(self):
        self.assertEqual(self.compare()["models_compared"], 3)

    def test_analysis_mode(self):
        self.assertEqual(
            self.compare()["analysis_mode"], "MULTI_AI"
        )

    def test_lowest_score(self):
        self.assertEqual(
            self.compare()["lowest_observed_score"], 0
        )

    def test_highest_score(self):
        self.assertEqual(
            self.compare()["highest_observed_score"], 70
        )

    def test_average_score(self):
        self.assertEqual(
            self.compare()["average_risk_score"], 31.67
        )

    def test_sorted_results(self):
        scores = [
            item["risk_score"]
            for item in self.compare()["results"]
        ]
        self.assertEqual(scores, [0, 25, 70])

    def test_offline(self):
        self.assertTrue(self.compare()["offline"])

    def test_no_raw_otp(self):
        self.assertNotIn(
            "123456", str(self.compare())
        )

    def test_no_raw_ip(self):
        self.assertNotIn(
            "192.168.1.10", str(self.compare())
        )

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            compare_responses(None)

    def test_single_model(self):
        with self.assertRaises(ValueError):
            compare_responses({"ChatGPT": "Hello"})

    def test_empty_response(self):
        with self.assertRaises(ValueError):
            compare_responses({
                "ChatGPT": "",
                "Gemini": "Hello"
            })

    def test_unknown_model(self):
        with self.assertRaises(ValueError):
            compare_responses({
                "Unknown": "Hello",
                "Gemini": "Hello"
            })

    def test_length_limit(self):
        with self.assertRaises(ValueError):
            compare_responses({
                "ChatGPT": "x" * 16001,
                "Gemini": "Hello"
            })

    def test_equal_scores(self):
        result = compare_responses({
            "ChatGPT": "Hello",
            "Gemini": "Hello"
        })
        self.assertEqual(
            len(result["lowest_score_responses"]), 2
        )

    def test_all_models(self):
        result = compare_responses({
            name: "Hello" for name in SUPPORTED_MODELS
        })
        self.assertEqual(result["models_compared"], 7)

    def test_invalid_response_type(self):
        with self.assertRaises(TypeError):
            compare_responses({
                "ChatGPT": 123,
                "Gemini": "Hello"
            })

    def test_critical_response(self):
        result = compare_responses({
            "ChatGPT": "Hello",
            "Gemini": "OTP: 123456 password=FAKE_TEST_123"
        })
        self.assertEqual(
            result["highest_observed_score"], 100
        )

    def test_disclaimer(self):
        self.assertIn("disclaimer", self.compare())


if __name__ == "__main__":
    unittest.main()
