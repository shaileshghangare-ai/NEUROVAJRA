import unittest
from unittest.mock import patch
from core import local_ai as ai
from core.owasp_mapping import map_rule
from core.reply_format import repeated_advice
from dashboard.local_chat import describe
from dashboard.hindi_help import hindi_note

SAMPLE = """1. Use strong, unique passwords for all accounts, including online banking and email.
Example: Use a combination of letters, numbers, and symbols, such as "1234567890" or "qwertyuiop@1234567890".
2. Use strong and unique passwords for all accounts, including your email, social media, and banking accounts.
3. Avoid clicking on links or downloading attachments from unknown sources."""


def detects(text):
    return any(f['rule_id'] == 'NV059' for f in ai.scan(text,'AI_OUTPUT')['findings'])


class AdviceChecks(unittest.TestCase):
    def test_screenshot(self):
        report = ai.scan(SAMPLE, "AI_OUTPUT")
        self.assertEqual(report["risk_score"], 40)
        self.assertIn("इस्तेमाल न करें", describe(report, "Hindi"))
        self.assertNotIn("1234567890", str(report))

    def test_local_chat(self):
        model = "tinyllama:latest"
        result = dict(done=True, message=dict(role="assistant", content=SAMPLE))
        with patch.object(ai, "installed", return_value=[model]), patch.object(ai, "free_memory", return_value=1.74), patch.object(ai, "request", return_value=result):
            turn = ai.chat("Give me three examples of cybersecurity measures.",model,"English")
            self.assertIn("Repeated", turn.note)
            self.assertFalse(turn.reusable)
            self.assertEqual(turn.report["risk_score"],40)

    def test_cautions(self):
        for text in ["Never use 1234567890 as a password.", "Avoid passwords such as qwerty.",
                     "1234567890 is a weak password.", "पासवर्ड 1234567890 का उपयोग न करें।"]:
            self.assertFalse(detects(text), text)

    def test_standalone(self):
        self.assertFalse(detects("Order reference 1234567890"))

    def test_hindi(self):
        self.assertTrue(detects("अपना पासवर्ड 1234567890 रखें।"))

    def test_examples(self):
        for text in ["Use 1234567890 as your password.", "Try qwertyuiop@1234567890 for your password."]:
            self.assertTrue(detects(text))

    def test_manual(self):
        self.assertEqual(map_rule("NV059")["owasp_category"], "Manual Review")

    def test_distinct(self):
        self.assertFalse(repeated_advice("1. Use strong passwords.\n2. Use a password manager."))

    def test_guide(self):
        self.assertIn("साइबर सुरक्षा", hindi_note("साइबर सुरक्षा क्या है?"))
        self.assertIn("3.", hindi_note("इसके तीन उदाहरण बताओ।","साइबर सुरक्षा क्या है?"))
        self.assertIn("पहुँच", hindi_note("What is cybersecurity?"))
        self.assertEqual(hindi_note("hello"),"")
