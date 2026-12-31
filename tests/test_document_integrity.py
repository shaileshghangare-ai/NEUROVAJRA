import unittest

from core.document_integrity import (
    document_hash,
    verify_integrity,
    validate_source,
    verify_document
)


class TestDocumentIntegrity(unittest.TestCase):

    def setUp(self):
        self.text = "Approved security document"
        self.digest = document_hash(self.text)

        self.registry = {
            "internal_docs": {
                "DOC001": self.digest
            }
        }

    def test_hash_length(self):
        self.assertEqual(len(self.digest), 64)

    def test_same_document(self):
        self.assertTrue(
            verify_integrity(self.text, self.digest)
        )

    def test_modified_document(self):
        self.assertFalse(
            verify_integrity("Changed document", self.digest)
        )

    def test_trusted_source(self):
        self.assertTrue(
            validate_source("internal_docs", {"internal_docs"})
        )

    def test_unknown_source(self):
        self.assertFalse(
            validate_source("unknown", {"internal_docs"})
        )

    def test_invalid_hash(self):
        with self.assertRaises(ValueError):
            verify_integrity("Example", "invalid")

    def test_invalid_document(self):
        with self.assertRaises(TypeError):
            document_hash(None)

    def test_document_limit(self):
        with self.assertRaises(ValueError):
            document_hash("A" * 16001)

    def test_approved_document(self):
        result = verify_document(
            self.text, "internal_docs", "DOC001", self.registry
        )
        self.assertTrue(result["approved"])

    def test_tampered_document(self):
        result = verify_document(
            "Modified", "internal_docs", "DOC001", self.registry
        )
        self.assertFalse(result["approved"])
        self.assertEqual(result["integrity_status"], "MODIFIED")

    def test_unknown_document(self):
        result = verify_document(
            self.text, "internal_docs", "DOC999", self.registry
        )
        self.assertFalse(result["approved"])

    def test_untrusted_document(self):
        result = verify_document(
            self.text, "unknown", "DOC001", self.registry
        )
        self.assertFalse(result["approved"])

    def test_invalid_source_id(self):
        with self.assertRaises(ValueError):
            validate_source("../example", {"internal_docs"})

    def test_known_sha256(self):
        self.assertEqual(
            document_hash("abc"),
            "ba7816bf8f01cfea414140de5dae2223"
            "b00361a396177a9cb410ff61f20015ad"
        )


if __name__ == "__main__":
    unittest.main()
