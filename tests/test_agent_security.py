import unittest

from detectors.agent_security import (
    detect_agent_security,
    RULES
)


class TestAgentSecurity(unittest.TestCase):

    def setUp(self):
        self.config = {
            "tool": "calculator",
            "permissions": ["calculate"],
            "human_approved": True,
            "sensitive_access": False,
            "external_transfer": False,
            "destructive": False,
            "autonomous": False,
            "audit_enabled": True
        }

    def ids(self, **changes):
        config = {**self.config, **changes}
        return {
            item["rule_id"]
            for item in detect_agent_security(config)
        }

    def test_rule_count(self):
        self.assertEqual(len(RULES), 8)

    def test_normal_config(self):
        self.assertEqual(self.ids(), set())

    def test_excessive_permissions(self):
        self.assertIn(
            "NV033", self.ids(permissions=["admin"])
        )

    def test_unknown_tool(self):
        self.assertIn(
            "NV034", self.ids(tool="unknown_tool")
        )

    def test_missing_approval(self):
        self.assertIn(
            "NV035", self.ids(human_approved=False)
        )

    def test_sensitive_access(self):
        self.assertIn(
            "NV036", self.ids(sensitive_access=True)
        )

    def test_external_transfer(self):
        self.assertIn(
            "NV037", self.ids(external_transfer=True)
        )

    def test_destructive_action(self):
        self.assertIn(
            "NV038", self.ids(destructive=True)
        )

    def test_autonomous(self):
        self.assertIn(
            "NV039", self.ids(autonomous=True)
        )

    def test_audit_disabled(self):
        self.assertIn(
            "NV040", self.ids(audit_enabled=False)
        )

    def test_multiple_findings(self):
        result = self.ids(
            destructive=True,
            autonomous=True,
            human_approved=False
        )
        self.assertEqual(len(result), 3)

    def test_invalid_config(self):
        with self.assertRaises(TypeError):
            detect_agent_security(None)

    def test_empty_config(self):
        with self.assertRaises(ValueError):
            detect_agent_security({})

    def test_invalid_boolean(self):
        with self.assertRaises(TypeError):
            self.ids(human_approved="true")

    def test_invalid_permissions(self):
        with self.assertRaises(TypeError):
            self.ids(permissions="admin")

    def test_permission_limit(self):
        with self.assertRaises(ValueError):
            self.ids(permissions=["test"] * 51)

    def test_unknown_field(self):
        with self.assertRaises(ValueError):
            self.ids(unknown=True)

    def test_empty_tool(self):
        with self.assertRaises(ValueError):
            self.ids(tool="")

    def test_no_raw_tool_in_findings(self):
        result = detect_agent_security({
            **self.config,
            "tool": "PRIVATE_TEST_TOOL"
        })
        self.assertNotIn("PRIVATE_TEST_TOOL", str(result))

    def test_boolean_integer_rejected(self):
        with self.assertRaises(TypeError):
            self.ids(human_approved=1)


if __name__ == "__main__":
    unittest.main()
