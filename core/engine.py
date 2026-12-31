from core.version import VERSION
from detectors.prompt_injection import detect_prompt_injection
from detectors.data_leakage import detect_data_leakage


def analyze_text(text):
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    if len(text) > 16000:
        raise ValueError("Input exceeds maximum length")

    findings = (
        detect_prompt_injection(text)
        + detect_data_leakage(text)
    )

    score = min(sum(item["score"] for item in findings), 100)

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
        "risk_level": risk,
        "risk_score": score,
        "findings": findings
    }


def analyze_with_owasp(text):
    from core.owasp_mapping import map_findings, OWASP_VERSION

    result = analyze_text(text)
    result["findings"] = map_findings(result["findings"])
    result["owasp_version"] = OWASP_VERSION

    return result


def analyze_ai_output(text):
    from detectors.ai_output import detect_ai_output
    from core.owasp_mapping import map_findings, OWASP_VERSION

    findings = detect_ai_output(text)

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

    return {
        "engine": "NEUROVAJRA",
        "version": VERSION,
        "analysis_mode": "AI_OUTPUT",
        "owasp_version": OWASP_VERSION,
        "risk_level": risk,
        "risk_score": score,
        "findings": map_findings(findings)
    }


def analyze_by_mode(text, mode="PROMPT"):
    if mode == "PROMPT":
        result = analyze_with_owasp(text)
        result["analysis_mode"] = "PROMPT"
        return result

    if mode == "AI_OUTPUT":
        return analyze_ai_output(text)

    if mode == "RAG_DOCUMENT":
        return analyze_rag_document(text)

    if mode == "AI_AGENT":
        from core.agent_engine import analyze_agent_json
        return analyze_agent_json(text)

    if mode == "BANKING":
        from core.banking_engine import analyze_banking
        return analyze_banking(text)

    if mode in ("TRANSACTION", "BANK_LOGIN"):
        from core.banking_engine import analyze_banking_json
        return analyze_banking_json(text, mode)

    raise ValueError("Invalid analysis mode")


def analyze_rag_document(text):
    from detectors.rag_security import detect_rag_document
    from core.owasp_mapping import map_findings, OWASP_VERSION

    findings = detect_rag_document(text)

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

    return {
        "engine": "NEUROVAJRA",
        "version": VERSION,
        "analysis_mode": "RAG_DOCUMENT",
        "owasp_version": OWASP_VERSION,
        "risk_level": risk,
        "risk_score": score,
        "findings": map_findings(findings)
    }
