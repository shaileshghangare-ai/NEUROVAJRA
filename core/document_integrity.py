import hashlib
import hmac
import re


def document_hash(text):
    if not isinstance(text, str):
        raise TypeError("Document must be a string")

    if len(text) > 16000:
        raise ValueError("Document exceeds maximum length")

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


def verify_integrity(text, expected_hash):
    if not isinstance(expected_hash, str):
        raise TypeError("Expected hash must be a string")

    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected_hash):
        raise ValueError("Invalid SHA256 hash")

    actual_hash = document_hash(text)

    return hmac.compare_digest(
        actual_hash,
        expected_hash.lower()
    )


def validate_source(source_id, trusted_sources):
    if not isinstance(source_id, str):
        raise TypeError("Source ID must be a string")

    if not isinstance(trusted_sources, (set, frozenset, list, tuple)):
        raise TypeError("Invalid trusted sources")

    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,100}", source_id):
        raise ValueError("Invalid source ID")

    return source_id in trusted_sources


def verify_document(text, source_id, document_id, registry):
    if not isinstance(registry, dict):
        raise TypeError("Invalid document registry")

    if not isinstance(document_id, str):
        raise TypeError("Invalid document ID")

    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,100}", document_id):
        raise ValueError("Invalid document ID")

    document_hash(text)

    trusted = validate_source(source_id, set(registry))

    if not trusted:
        return {
            "source_status": "UNTRUSTED",
            "integrity_status": "NOT_VERIFIED",
            "approved": False
        }

    documents = registry[source_id]

    if not isinstance(documents, dict):
        raise ValueError("Invalid source registry")

    if document_id not in documents:
        return {
            "source_status": "ALLOWLISTED",
            "integrity_status": "UNKNOWN_DOCUMENT",
            "approved": False
        }

    matched = verify_integrity(
        text,
        documents[document_id]
    )

    return {
        "source_status": "ALLOWLISTED",
        "integrity_status": "MATCH" if matched else "MODIFIED",
        "approved": matched
    }
