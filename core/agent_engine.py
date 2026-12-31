from core.version import VERSION
from core.owasp_mapping import map_findings, OWASP_VERSION
from detectors.agent_security import detect_agent_security


TOOL_PERMISSIONS = {
    "calculator": frozenset({"calculate"}),
    "document_reader": frozenset({"read_public"}),
    "knowledge_search": frozenset({"search"}),
    "report_generator": frozenset({"generate_report"})
}


def analyze_agent(config):
    findings = detect_agent_security(config)

    tool = config["tool"]
    permissions = set(config["permissions"])

    allowed = TOOL_PERMISSIONS.get(tool, frozenset())

    if permissions - allowed:
        if not any(
            item["rule_id"] == "NV033"
            for item in findings
        ):
            findings.append({
                "rule_id": "NV033",
                "category": "Tool Permission Mismatch",
                "score": 40
            })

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
        "analysis_mode": "AI_AGENT",
        "risk_level": risk,
        "risk_score": score,
        "findings_count": len(findings),
        "review_required": bool(findings),
        "simulation_only": True,
        "execution_enabled": False,
        "owasp_version": OWASP_VERSION,
        "findings": map_findings(findings)
    }


def analyze_agent_json(text):
    import json

    if not isinstance(text, str):
        raise TypeError("Agent input must be JSON text")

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
        config = json.loads(
            text,
            object_pairs_hook=unique_keys,
            parse_constant=reject_constant
        )
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Invalid agent configuration") from exc

    return analyze_agent(config)
