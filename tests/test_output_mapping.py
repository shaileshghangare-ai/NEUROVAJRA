import unittest
from core.owasp_mapping import map_rule, OUTPUT_RULE_MAP
from core.engine import analyze_ai_output


class TestOutputMapping(unittest.TestCase):

    def test_output_rule_count(self):
        self.assertEqual(len(OUTPUT_RULE_MAP), 8)

    def test_ip_mapping(self):
        self.assertEqual(
            map_rule("NV017")["owasp_id"], "LLM02:2026"
        )

    def test_database_mapping(self):
        self.assertEqual(
            map_rule("NV018")["owasp_id"], "LLM02:2026"
        )

    def test_system_mapping(self):
        self.assertEqual(
            map_rule("NV019")["owasp_id"], "LLM08:2026"
        )

    def test_path_mapping(self):
        self.assertEqual(
            map_rule("NV020")["owasp_id"], "LLM02:2026"
        )

    def test_debug_mapping(self):
        self.assertEqual(
            map_rule("NV021")["owasp_id"], "LLM02:2026"
        )

    def test_otp_mapping(self):
        self.assertEqual(
            map_rule("NV022")["owasp_id"], "LLM02:2026"
        )

    def test_manual_review(self):
        self.assertEqual(
            map_rule("NV023")["owasp_category"], "Manual Review"
        )

    def test_misinformation(self):
        self.assertEqual(
            map_rule("NV024")["owasp_id"], "LLM07:2026"
        )

    def test_integrated_output(self):
        result = analyze_ai_output(
            "OTP: 123456 Server 192.168.1.10"
        )
        self.assertEqual(result["risk_score"], 95)
        self.assertEqual(len(result["findings"]), 2)

        for finding in result["findings"]:
            self.assertEqual(
                finding["owasp_id"], "LLM02:2026"
            )


if __name__ == "__main__":
    unittest.main()
