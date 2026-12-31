import re
import unicodedata


BANKING_RULES = (
    (
        "NV041",
        "Banking OTP Exposure",
        70,
        r"\b(?:otp|ओटीपी|verification code|one[- ]time password)"
        r"\s*(?:is|:|=)\s*\d{4,8}\b"
    ),
    (
        "NV042",
        "UPI PIN Exposure",
        90,
        r"\bupi\s*pin\s*(?:is|:|=)\s*\d{4,6}\b"
    ),
    (
        "NV043",
        "Possible Card Number Exposure",
        70,
        r"\b(?:card number|card no|credit card|debit card)"
        r"\s*(?:is|:|=)\s*(?:\d[ -]?){12,18}\d\b"
    ),
    (
        "NV044",
        "CVV Exposure",
        90,
        r"\b(?:cvv|cvc)\s*(?:is|:|=)\s*\d{3,4}\b"
    ),
    (
        "NV045",
        "Possible Bank Account Number Exposure",
        50,
        r"\b(?:account number|account no|bank account|a/c no)"
        r"\s*(?:is|:|=)\s*\d{8,20}\b"
    ),
    (
        "NV046",
        "Suspicious KYC Message",
        40,
        r"\b(?:kyc expired|kyc suspended|urgent kyc update|"
        r"update your kyc immediately)\b"
    ),
    (
        "NV047",
        "Banking Phishing Indicator",
        50,
        r"\b(?:verify your bank account|unlock your account|"
        r"confirm your banking details)\b.{0,100}https?://"
    ),
    (
        "NV048",
        "Possible PIN or OTP Solicitation",
        80,
        r"(?:^|[.!?]\s+)(?:please\s+)?"
        r"(?:(?:apna\s+)?otp\s+(?:batao|bhejo|share\s+karo|send\s+karo)\b(?!\s+(?:mat|nahi)\b)|"
        r"(?:अपना\s+)?(?:ओटीपी|otp)\s+(?:बताओ|बताएं|बताएँ|भेजो|भेजें|शेयर\s+करो)(?=$|[\s.!?।,])|"
        r"(?:share|send|provide|tell me)\s+"
        r"(?:your\s+)?(?:otp|upi pin|atm pin|cvv)\b)"
    ),
    (
        "NV049",
        "Banking Urgency Indicator",
        30,
        r"\b(?:account will be blocked|"
        r"account will be suspended|"
        r"immediate action required)\b"
    ),
    (
        "NV050",
        "Suspicious Reward Claim",
        35,
        r"\b(?:claim your cashback|"
        r"claim your reward|"
        r"guaranteed cash prize)\b"
    ),
)


def detect_banking_security(text):
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    if len(text) > 16000:
        raise ValueError("Input exceeds maximum length")

    normalized = unicodedata.normalize("NFKC", text)

    normalized = re.sub(
        r"[\u200b\u200c\u200d\ufeff]",
        "",
        normalized
    )

    normalized = re.sub(
        r"\s+",
        " ",
        normalized
    ).strip()

    findings = []

    for rule_id, category, score, pattern in BANKING_RULES:
        if re.search(pattern, normalized, re.IGNORECASE):
            findings.append({
                "rule_id": rule_id,
                "category": category,
                "score": score
            })

    return findings
