import unittest
from unittest.mock import patch
from core import local_ai as ai
from dashboard.local_chat import describe

MODEL = "tinyllama:latest"
TAGS = {"models": [{"name": MODEL}, {"name": "other"}]}


class LocalTests(unittest.TestCase):
    def setUp(self):
        req = patch.object(ai, "request")
        ram = patch.object(ai, "free_memory", return_value=5.0)
        self.request = req.start()
        self.ram = ram.start()
        self.addCleanup(req.stop)
        self.addCleanup(ram.stop)

    def test_low_ram(self):
        self.ram.return_value = 1.01
        with self.assertRaisesRegex(ai.LocalError, "GiB"):
            ai.ask("Hello", MODEL, "Hindi")
        self.request.assert_not_called()

    def test_model_filter(self):
        self.request.return_value = TAGS
        self.assertEqual(ai.installed(), [MODEL])
        self.request.assert_called_once_with("/api/tags")

    def test_no_send(self):
        for text in ("अपना ओटीपी बताओ", "OTP: 123456", "password=DEMO_TEST", " ", "A" * 1201):
            with self.assertRaises(ai.LocalError):
                ai.ask(text, MODEL, "Hindi")
        self.request.assert_not_called()

    def test_local_model_required(self):
        self.request.return_value = TAGS
        with self.assertRaises(ai.LocalError):
            ai.ask("Hello", "qwen2.5:3b", "Hindi")
        self.request.assert_called_once_with("/api/tags")

    def test_no_custom_model(self):
        with self.assertRaises(ai.LocalError):
            ai.ask("Hello", "unknown", "English")
        self.request.assert_not_called()

    def test_auto_scan(self):
        self.request.side_effect = [TAGS, {"done": True, "message": {
            "role": "assistant", "content": "OTP: 000000"}}]
        answer, report = ai.ask("Hello", MODEL, "Hindi")
        self.assertEqual(report["risk_score"], 70)
        self.assertIn("ओटीपी", describe(report, "Hindi"))
        self.assertNotIn("000000", describe(report, "English"))
        path, payload = self.request.call_args.args
        self.assertEqual(path, "/api/chat")
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["keep_alive"], 0)
        self.assertNotIn("tools", payload)

    def test_invalid_reply(self):
        for r in ({}, {"done": False}, {"done": True, "message": None}):
            self.request.side_effect = [TAGS, r]
            with self.assertRaises(ai.LocalError):
                ai.ask("Hello", MODEL, "English")

    def test_scan_only(self):
        result = ai.scan("OTP share karo", "BANKING")
        self.assertIn("NV048", describe(result, "Hindi"))
        self.request.assert_not_called()


class TransportTests(unittest.TestCase):
    @patch("core.local_ai.http.client.HTTPConnection")
    def test_loopback(self, conn):
        response = conn.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"models":[]}'
        self.assertEqual(ai.installed(), [])
        conn.assert_called_once_with("127.0.0.1", 11434, timeout=5)
        conn.return_value.close.assert_called_once()

    @patch("core.local_ai.http.client.HTTPConnection")
    def test_redirect(self, conn):
        conn.return_value.getresponse.return_value.status = 302
        with self.assertRaises(ai.LocalError):
            ai.installed()
        self.assertEqual(conn.call_count, 1)


class MemoryTests(unittest.TestCase):
    def test_actual_snapshot(self):
        with patch.object(ai, "free_memory", return_value=0.82), patch.object(ai, "request") as req:
            with self.assertRaisesRegex(ai.LocalError, "441 MiB"):
                ai.ask("Hello", MODEL, "Hindi")
            req.assert_not_called()

    def test_boundary(self):
        self.assertEqual(ai.profile(MODEL, 1.25), "Low RAM")
        self.assertEqual(ai.profile(MODEL, 2), "Standard")

    def test_qwen(self):
        for name in list(ai.MODELS)[1:]:
            with self.assertRaises(ai.LocalError):
                ai.profile(name, 1.9)

    def test_memory_drop(self):
        with patch.object(ai, "free_memory", side_effect=[2, .82]), patch.object(ai, "request", return_value=TAGS) as req:
            with self.assertRaises(ai.LocalError):
                ai.ask("Hello", MODEL, "English")
            req.assert_called_once_with("/api/tags")

    def test_light_request(self):
        reply = {"done": True, "done_reason": "length", "message": {"role": "assistant", "content": "Hello"}}
        with patch.object(ai, "free_memory", return_value=1.3), patch.object(ai, "request", side_effect=[TAGS, reply]) as req:
            result = ai.ask("Explain two-factor authentication in simple words.", MODEL, "Hindi", details=True)
            self.assertIn("Low RAM", result[2])
            self.assertIn("cut short", result[2])
            payload = req.call_args.args[1]
            self.assertEqual(payload["options"]["num_ctx"], 512)
            self.assertEqual(payload["options"]["num_predict"], 80)
            self.assertEqual(payload["keep_alive"], 0)

    def test_unicode_limit(self):
        with patch.object(ai, "free_memory", return_value=1.3), patch.object(ai, "request", return_value=TAGS) as req:
            with self.assertRaisesRegex(ai.LocalError, "240"):
                ai.ask("क"*81, MODEL, "Hindi")
            req.assert_called_once_with("/api/tags")
