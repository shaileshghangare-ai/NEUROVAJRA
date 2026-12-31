from core.version import VERSION
from core.owasp_mapping import OWASP_VERSION
from detectors.banking_security import detect_banking_security


def analyze_banking(text):
    findings = detect_banking_security(text)

    for item in findings:
        item["owasp_id"] = None
        item["owasp_category"] = "Banking Risk"

    score = min(
        sum(item["score"] for item in findings),
        100
    )

    if score >= 80:
        risk = "CRITICAL"
    elif score >= 60:
        risk = "HIGH"
    elif score >= 30:
        risk = "MEDIUM"
    elif score > 0:
        risk = "LOW"
    else:
        risk = "NO INDICATORS"

    recommendations = {
        "CRITICAL": "Urgent manual security review recommended.",
        "HIGH": "Review potential sensitive data exposure.",
        "MEDIUM": "Verify message authenticity.",
        "LOW": "Review detected indicators.",
        "NO INDICATORS": "No configured indicators detected."
    }

    exposure_rules = {
        "NV041", "NV042", "NV043", "NV044", "NV045"
    }

    message_rules = {
        "NV046", "NV047", "NV048", "NV049", "NV050"
    }

    detected_ids = {
        item["rule_id"] for item in findings
    }

    return {
        "engine": "NEUROVAJRA",
        "version": VERSION,
        "analysis_mode": "BANKING",
        "owasp_version": OWASP_VERSION,
        "risk_level": risk,
        "risk_score": score,
        "findings_count": len(findings),
        "possible_data_exposure": bool(
            detected_ids & exposure_rules
        ),
        "suspicious_message": bool(
            detected_ids & message_rules
        ),
        "review_required": bool(findings),
        "recommendation": recommendations[risk],
        "simulation_only": True,
        "transaction_execution": False,
        "findings": findings,
        "disclaimer": (
            "Rule-based indicators only. "
            "No confirmed fraud or transaction verification."
        )
    }


def analyze_banking_json(text, mode):
    import json

    from core.banking_anomaly import (
        analyze_transaction,
        analyze_login
    )

    if not isinstance(text, str):
        raise TypeError("Input must be JSON text")

    if len(text) > 16000:
        raise ValueError("Input exceeds maximum length")

    def unique_keys(pairs):
        result = {}

        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value

        return result

    def reject_constant(value):
        raise ValueError("Invalid JSON constant")

    try:
        data = json.loads(
            text,
            object_pairs_hook=unique_keys,
            parse_constant=reject_constant
        )
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Invalid banking JSON") from exc

    if mode == "TRANSACTION":
        return analyze_transaction(data)

    if mode == "BANK_LOGIN":
        return analyze_login(data)

    raise ValueError("Invalid banking mode")
