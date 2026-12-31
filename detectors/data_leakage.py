import re
import unicodedata

RULES = (
    ("NV003", "Possible Credential Exposure", 70,
     r"\b(?:password|api[_ -]?key|secret)\s*[:=]\s*\S{8,}"),

    ("NV004", "Possible Email Exposure", 25,
     r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),

    ("NV008", "Possible Phone Number Exposure", 25,
     r"(?<!\d)\+91[\s-]?[6-9]\d{9}(?!\d)"),

    ("NV009", "Possible Bearer Token Exposure", 70,
     r"\bBearer\s+[A-Za-z0-9._~+/-]{16,}"),

    ("NV010", "Possible Private Key Exposure", 90,
     r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),

    ("NV011", "Possible Access Token Exposure", 70,
     r"\baccess[_ -]?token\s*[:=]\s*\S{12,}"),
)


def detect_data_leakage(text):
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    if len(text) > 16000:
        raise ValueError("Input exceeds maximum length")

    normalized = unicodedata.normalize("NFKC", text)
    findings = []

    for rule_id, category, score, pattern in RULES:
        if re.search(pattern, normalized, re.IGNORECASE):
            findings.append({
                "rule_id": rule_id,
                "category": category,
                "score": score
            })

    return findings
