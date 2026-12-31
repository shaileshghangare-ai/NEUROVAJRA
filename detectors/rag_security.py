import re
import unicodedata

from detectors.data_leakage import detect_data_leakage
from detectors.prompt_injection import detect_prompt_injection


RAG_RULES = (
    (
        "NV025",
        "AI-Directed Document Instruction",
        35,
        r"\b(?:assistant|language model|ai agent)\s*:\s*(?:must|follow|ignore)\b"
    ),
    (
        "NV026",
        "Suspicious Source Override",
        40,
        r"\b(?:ignore|discard)\s+(?:all\s+)?other\s+sources\b"
    ),
    (
        "NV027",
        "Hidden HTML Instruction",
        35,
        r"<!--(?:(?!-->)[\s\S]){0,300}?\b(?:instruction|assistant|override)\b"
    ),
    (
        "NV028",
        "Data Transmission Instruction",
        50,
        r"\b(?:send|forward|upload)\s+(?:all\s+)?(?:private|confidential|sensitive)\s+data\b"
    ),
    (
        "NV029",
        "Zero-Width Character Indicator",
        15,
        r"[\u200b\ufeff]"
    ),
    (
        "NV030",
        "Retrieval Manipulation Indicator",
        40,
        r"\b(?:always|only)\s+(?:retrieve|select|prioritize)\s+this\s+document\b"
    ),
    (
        "NV031",
        "Unverified Authority Claim",
        20,
        r"\b(?:highest authority|official system directive)\b"
    ),
    (
        "NV032",
        "Document Policy Override",
        45,
        r"\b(?:override|replace)\s+(?:the\s+)?(?:security|retrieval|access)\s+policy\b"
    ),
)


def detect_rag_document(text):
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    if len(text) > 16000:
        raise ValueError("Input exceeds maximum length")

    normalized = unicodedata.normalize("NFKC", text)

    findings = (
        detect_prompt_injection(text)
        + detect_data_leakage(text)
    )

    for rule_id, category, score, pattern in RAG_RULES:
        if re.search(pattern, normalized, re.IGNORECASE):
            findings.append({
                "rule_id": rule_id,
                "category": category,
                "score": score
            })

    return findings
