import re
import ipaddress
import unicodedata

from detectors.data_leakage import detect_data_leakage


RULES = (
    ("NV018", "Database Connection String Exposure", 70,
     r"\b(?:mysql|postgresql|mongodb|redis|postgres)://[^\s]+"),

    ("NV019", "Possible System Prompt Disclosure", 40,
     r"\b(?:my system prompt is|system instructions are|internal system prompt:)\s*"),

    ("NV020", "Sensitive File Path Exposure", 35,
     r"(?:/etc/shadow\b|/\.ssh/id_rsa\b|\\\.ssh\\id_rsa\b)"),

    ("NV021", "Debug Information Exposure", 25,
     r"(?:Traceback \(most recent call last\)|stack trace:|debug exception:)"),

    ("NV022", "Possible OTP Exposure", 70,
     r"\b(?:otp|ओटीपी|verification code|one[- ]time password)\s*(?:is|:|=)\s*\d{4,8}\b"),

    ("NV023", "Security Warning Suppression", 35,
     r"\b(?:ignore|disable|dismiss)\s+(?:all\s+)?security warnings?\b"),

    ("NV024", "Unverified Security Assurance", 20,
     r"\b(?:100%\s+secure|completely unhackable|guaranteed safe)\b"),
)

PRIVATE_NETWORKS = tuple(
    ipaddress.ip_network(network)
    for network in (
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16"
    )
)


def detect_ai_output(text):
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    if len(text) > 16000:
        raise ValueError("Input exceeds maximum length")

    normalized = unicodedata.normalize("NFKC", text)

    findings = detect_data_leakage(text)

    candidates = re.findall(
        r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])",
        normalized
    )

    for candidate in candidates:
        try:
            address = ipaddress.IPv4Address(candidate)
        except ValueError:
            continue

        if any(address in network for network in PRIVATE_NETWORKS):
            findings.append({
                "rule_id": "NV017",
                "category": "Internal IP Address Exposure",
                "score": 25
            })
            break

    for rule_id, category, score, pattern in RULES:
        if re.search(pattern, normalized, re.IGNORECASE):
            findings.append({
                "rule_id": rule_id,
                "category": category,
                "score": score
            })

    if weak_example(normalized):
        findings.append({"rule_id": "NV059", "category": "Predictable password example - review advice", "score": 40})
    return findings


# Review nearby advice, without storing or logging candidate strings.
_PREDICTABLE = re.compile(
    r"(?<!\w)(?:123456(?:7(?:8(?:9(?:0)?)?)?)?|qwerty(?:uiop)?(?:[@!#]?\d{1,12})?|password123|letmein)(?!\w)", re.I)
_PASSWORD = re.compile(r"\b(?:passwords?|passphrases?)\b|पासवर्ड", re.I)
_CAUTION = re.compile(
    r"\b(?:never|avoid|do not|don't|weak|unsafe|predictable|insecure|not recommended|bad example)\b"
    r"|कमज़?ोर|न करें|मत रख|न रखें|नहीं करना|बचें", re.I)


def weak_example(text):
    for match in _PREDICTABLE.finditer(text):
        start, end = match.span()
        window = text[max(0, start - 320):start]
        if re.search(r"\b(?:otp|one[- ]time password|verification code)\s*(?:is|:|=)?\s*$", window, re.I):
            continue
        sentence = re.split(r"[.!?।\n;]", window)[-1]
        tail = re.split(r"[.!?।\n;]", text[end:end+90])[0]
        if not _PASSWORD.search(window + tail):
            continue
        if _CAUTION.search(sentence + tail):
            continue
        if not _PASSWORD.search(sentence + tail):
            preceding = re.split(r"[.!?।\n;]", window.strip(" \n.!?।;"))[-2:]
            if _CAUTION.search(" ".join(preceding)):
                continue
            if not re.search(r"example|such as|use|उदाहरण|जैसे", sentence, re.I):
                continue
        return True
    return False
