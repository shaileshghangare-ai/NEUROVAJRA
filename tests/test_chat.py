import unittest
from unittest.mock import patch
from core import local_ai as ai

MODEL = "tinyllama:latest"


class ChatTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(ai, "free_memory", return_value=1.69))
        self.installed = self.enterContext(patch.object(ai, "installed", return_value=[MODEL]))
        self.request = self.enterContext(patch.object(ai, "request"))

    def send(self, answer="सरल हिंदी में जवाब।", history=(), action="ask", clipped=False,
             lang="Hindi", question="What is cybersecurity? Explain in simple words."):
        self.request.return_value = {"message": {"role": "assistant", "content": answer},
                                     "done": True, "done_reason": "length" if clipped else "stop"}
        return ai.chat(question, MODEL, lang, history, action)

    def messages(self):
        return self.request.call_args.args[1]["messages"]

    def test_hindi(self):
        self.assertFalse(self.send().needs_hindi)
        self.assertIn("हिंदी", self.messages()[-1]["content"])

    def test_retry(self):
        first = self.send("English reply.")
        self.assertTrue(first.needs_hindi)
        self.assertFalse(self.send(history=[first], action="retry").needs_hindi)
        self.assertEqual(len(self.messages()), 2)
        self.assertIn("केवल हिंदी", self.messages()[-1]["content"])

    def test_context(self):
        first = self.send()
        second = self.send(history=[first], question="Example?")
        self.assertTrue(second.used_context)
        self.assertEqual(self.messages()[-2]["content"], first.answer)

    def test_context_cap(self):
        self.send(history=[self.send()]*8)
        self.assertEqual(len(self.messages()), 4)

    def test_change_language(self):
        self.assertFalse(self.send(history=[self.send()], lang="English").used_context)

    def test_continue(self):
        first = self.send("First", clipped=True, lang="English")
        result = self.send("second.", [first], "continue", lang="English")
        self.assertEqual(result.answer, "First second.")
        self.assertFalse(result.clipped)
        self.assertGreaterEqual(result.seconds, 0)

    def test_scan_combined(self):
        first = self.send("First", clipped=True, lang="English")
        result = self.send("OTP: 000000", [first], "continue", lang="English")
        self.assertFalse(result.reusable)
        self.assertEqual(result.report["risk_score"], 70)

    def test_no_replay(self):
        first = self.send("OTP: 000000", clipped=True)
        self.assertFalse(self.send(history=[first]).used_context)
        self.assertNotIn("000000", str(self.messages()))
        with self.assertRaises(ai.LocalError):
            self.send(history=[first], action="continue")

    def test_no_history(self):
        with self.assertRaises(ai.LocalError):
            self.send(action="continue")
        self.request.assert_not_called()

    def test_new_input_guard(self):
        first = self.send()
        self.request.reset_mock()
        with self.assertRaises(ai.LocalError):
            self.send(history=[first], question="OTP: 000000")
        self.request.assert_not_called()

    def test_no_redundant_continue(self):
        with self.assertRaises(ai.LocalError):
            self.send(history=[self.send()], action="continue")

    def test_empty_model_reply(self):
        with self.assertRaises(ai.LocalError):
            self.send(answer=" ")

    def test_english_low_to_standard(self):
        q = "What is cybersecurity? Give a short definition."
        first = self.send("Cybersecurity is the practice of protecting information, systems, and networks from unauthorized access, theft, or damage. " * 3, lang="English", question=q, clipped=True)
        with patch.object(ai, "free_memory", return_value=2.02):
            reply = self.send("Examples.", [first], "follow", lang="English", question="Give me three examples of it.")
        self.assertTrue(reply.used_context)
        self.assertEqual(reply.mode, "Standard")
        self.assertIn(q, self.messages()[-1]["content"])

    def test_low_ram_keeps_topic(self):
        first = self.send("Cybersecurity protects information. " + "More information. " * 24, lang="English")
        self.send("Examples", [first], lang="English", question="Give me three examples of it.")
        self.assertTrue(self.messages()[-2]["content"].startswith("Cybersecurity"))

    def test_missing_history(self):
        for question in ("Give me three examples of it.", "इसके तीन उदाहरण बताओ।"):
            with self.assertRaisesRegex(ai.LocalError, "No previous"):
                self.send(question=question)
        self.request.assert_not_called()

    def test_explicit_follow(self):
        with self.assertRaises(ai.LocalError):
            self.send(question="More?", action="follow")
        self.request.assert_not_called()

    def test_block_flagged_context(self):
        first = self.send("OTP: 000000")
        self.request.reset_mock()
        with self.assertRaises(ai.LocalError):
            self.send(history=[first], question="What else?", action="follow")
        self.request.assert_not_called()

    def test_hindi_follow(self):
        first = self.send("साइबर सुरक्षा डेटा की रक्षा करती है।", question="साइबर सुरक्षा क्या है?")
        result = self.send(history=[first], question="इसके तीन उदाहरण बताओ।")
        self.assertTrue(result.used_context)

    def test_screenshot_gap_then_repair(self):
        q = "Give me three examples of it."
        initial = self.send("Cybersecurity protects data.", lang="English")
        partial = self.send("1. Network security uses firewalls.\n2. Data encryption converts data into a form that is",
                            [initial], "follow", True, "English", q)
        self.assertTrue(partial.clipped)
        gap = self.send("3. Secure communication uses TLS.\n4. Access control",
                        [initial, partial], "continue", True, "English")
        self.assertEqual(gap.answer, partial.answer)
        self.assertIn("Only items 2 to 3", self.messages()[-1]["content"])
        self.assertIn("1/3", gap.note)
        fixed = self.send("2. Encryption protects data.\n3. TLS protects messages.\n4. Another item",
                          [initial, gap], "continue", True, "English")
        self.assertFalse(fixed.clipped)
        self.assertNotIn("4.", fixed.answer)
        self.assertIn("3/3", fixed.note)
        self.assertEqual(len(fixed.answer.splitlines()), 3)

    def test_overlap(self):
        first = self.send("Protect your personal data", clipped=True, lang="English")
        result = self.send("personal data carefully.", [first], "continue", lang="English")
        self.assertEqual(result.answer, "Protect your personal data carefully.")

    def test_exact_repeat(self):
        first = self.send("A short text", clipped=True, lang="English")
        repeat = self.send(first.answer, [first], "continue", lang="English")
        self.assertEqual(repeat.answer, first.answer)
        self.assertIn("ignored", repeat.note)

    def test_hindi_numbered(self):
        first = self.send()
        answer = self.send("१. पहला।\n२. दूसरा।\n३. तीसरा।\n४. चौथा।", [first], "follow", question="इसके तीन उदाहरण बताओ।")
        self.assertIn("3/3", answer.note)
        self.assertNotIn("चौथा", answer.answer)

    def test_numbered_flagged_extra(self):
        answer = self.send("1. A.\n2. B.\n3. C.\n4. OTP: 000000", lang="English", question="Give three examples.")
        self.assertFalse(answer.reusable)
        self.assertEqual(answer.report["risk_score"], 70)

    def test_same_item_continued(self):
        partial = self.send("1. Firewalls filter", lang="English", question="Give two examples.", clipped=True)
        answer = self.send("traffic.\n2. Encryption protects data.", [partial], "continue", lang="English")
        self.assertEqual(answer.answer, "1. Firewalls filter traffic.\n2. Encryption protects data.")
        self.assertFalse(answer.clipped)

    def test_repeated_example(self):
        answer = self.send("1. A.\n2. A.\n3. B.", lang="English", question="Give three examples.")
        self.assertTrue(answer.clipped)
        self.assertEqual(answer.answer, "1. A.")

    def test_hindi_screenshot(self):
        reply = self.send("Yes, only Hindi-speaking users can access the password or private code.",
                          question="साइबर सुरक्षा क्या है?")
        self.assertTrue(reply.needs_hindi)
        self.assertFalse(reply.context_ok)
        self.assertEqual(reply.report["risk_score"], 0)
        self.assertFalse(self.send(history=[reply]).used_context)

    def test_hindi_retry_does_not_echo_english_instruction(self):
        first = self.send("Wrong reply", question="साइबर सुरक्षा क्या है?")
        result = self.send("English again", [first], "retry")
        self.assertFalse(result.context_ok)
        for item in self.messages():
            for word in ("password", "private code", "Wrong reply"):
                self.assertNotIn(word, item["content"])

    def test_wrong_language_block(self):
        first = self.send("English again", clipped=True)
        self.request.reset_mock()
        for action in ("continue", "follow"):
            with self.assertRaises(ai.LocalError):
                self.send(history=[first], action=action)
        self.request.assert_not_called()

    def test_hindi_retry_restores_context(self):
        first = self.send("Wrong language")
        fixed = self.send(history=[first], action="retry")
        self.assertTrue(fixed.context_ok)
        self.assertTrue(self.send(history=[fixed], action="follow", question="और बताओ").used_context)

    def test_extra_topics(self):
        from dashboard.hindi_help import hindi_note
        for topic in ("Firewall", "फ़ायरवॉल", "मैलवेयर", "SIEM", "SOC"):
            self.assertTrue(hindi_note(topic))
