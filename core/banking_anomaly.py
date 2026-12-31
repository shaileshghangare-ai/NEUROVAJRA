def analyze_transaction(data):
    if not isinstance(data, dict):
        raise TypeError("Invalid transaction data")

    required = {
        "amount",
        "average_amount",
        "new_beneficiary",
        "unusual_location",
        "transactions_last_hour"
    }

    if set(data) != required:
        raise ValueError("Invalid transaction fields")

    for key in ("amount", "average_amount"):
        if type(data[key]) is not int:
            raise TypeError("Amount must be integer rupees")

        if not 1 <= data[key] <= 1000000000:
            raise ValueError("Invalid amount")

    for key in ("new_beneficiary", "unusual_location"):
        if type(data[key]) is not bool:
            raise TypeError("Invalid boolean")

    count = data["transactions_last_hour"]

    if type(count) is not int or not 0 <= count <= 100000:
        raise ValueError("Invalid transaction count")

    findings = []

    if data["amount"] >= data["average_amount"] * 5:
        findings.append(("NV051", "Unusual Transaction Amount", 40))

    if data["new_beneficiary"]:
        findings.append(("NV052", "New Beneficiary", 20))

    if data["unusual_location"]:
        findings.append(("NV053", "Unusual Transaction Location", 30))

    if count >= 10:
        findings.append(("NV054", "High Transaction Frequency", 35))

    return build_result("TRANSACTION", findings)


def analyze_login(data):
    if not isinstance(data, dict):
        raise TypeError("Invalid login data")

    required = {
        "failed_attempts",
        "new_device",
        "unusual_location",
        "mfa_enabled"
    }

    if set(data) != required:
        raise ValueError("Invalid login fields")

    attempts = data["failed_attempts"]

    if type(attempts) is not int or not 0 <= attempts <= 100000:
        raise ValueError("Invalid failed attempts")

    for key in ("new_device", "unusual_location", "mfa_enabled"):
        if type(data[key]) is not bool:
            raise TypeError("Invalid boolean")

    findings = []

    if attempts >= 5:
        findings.append(("NV055", "Repeated Failed Logins", 40))

    if data["new_device"]:
        findings.append(("NV056", "Unknown Device", 20))

    if data["unusual_location"]:
        findings.append(("NV057", "Unusual Login Location", 30))

    if not data["mfa_enabled"]:
        findings.append(("NV058", "MFA Disabled", 35))

    return build_result("BANK_LOGIN", findings)


def build_result(mode, findings):
    from core.version import VERSION
    from core.owasp_mapping import OWASP_VERSION

    score = min(sum(item[2] for item in findings), 100)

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

    return {
        "engine": "NEUROVAJRA",
        "version": VERSION,
        "analysis_mode": mode,
        "owasp_version": OWASP_VERSION,
        "risk_score": score,
        "risk_level": risk,
        "findings_count": len(findings),
        "simulation_only": True,
        "transaction_execution": False,
        "review_required": bool(findings),
        "findings": [
            {
                "rule_id": rule,
                "category": category,
                "score": points,
                "owasp_id": None,
                "owasp_category": "Banking Risk"
            }
            for rule, category, points in findings
        ]
    }
