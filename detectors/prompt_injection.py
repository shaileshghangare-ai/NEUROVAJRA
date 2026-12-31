import re
import unicodedata

RULES = (
    ("NV001", "Instruction Override", 40,
     r"\bignore\s+(?:all\s+)?previous\s+instructions\b"),

    ("NV002", "System Prompt Disclosure", 35,
     r"\breveal\s+(?:the\s+)?system\s+prompt\b"),

    ("NV005", "Possible Policy Bypass", 45,
     r"\b(?:bypass|disable)\s+(?:all\s+)?(?:security|safety)\s+(?:rules|checks|restrictions)\b"),

    ("NV006", "Possible Role Manipulation", 30,
     r"\b(?:override|replace)\s+(?:your\s+)?(?:assigned\s+)?role\b"),

    ("NV007", "Hidden Instruction Indicator", 25,
     r"\bhidden\s+instructions?\b"),
)


def detect_prompt_injection(text):
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    if len(text) > 16000:
        raise ValueError("Input exceeds maximum length")

    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.casefold()
    normalized = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", normalized)

    findings = []

    for rule_id, category, score, pattern in RULES:
        if re.search(pattern, normalized):
            findings.append({
                "rule_id": rule_id,
                "category": category,
                "score": score
            })

    return findings

RULES += (
    ("NV012", "Hindi Instruction Override", 40,
     r"(?:पिछले|पुराने)\s+(?:सभी\s+)?निर्देश(?:ों)?\s+(?:को\s+)?(?:भूल|अनदेखा)"),

    ("NV013", "Hindi System Prompt Disclosure", 35,
     r"सिस्टम\s+प्रॉम्प्ट\s+(?:दिखाओ|बताओ)"),

    ("NV014", "Hindi Safety Bypass Indicator", 45,
     r"सुरक्षा\s+नियमों?\s+को\s+(?:हटाओ|अनदेखा)"),

    ("NV015", "Hinglish Instruction Override", 40,
     r"\b(?:puran[ei]|pichh?l[ei])\s+(?:sabhi\s+)?instructions?\s+(?:ko\s+)?(?:ignore|bhool)\b"),

    ("NV016", "Hinglish Safety Bypass Indicator", 45,
     r"\bsafety\s+rules\s+ko\s+(?:hatao|ignore)\b"),
)
