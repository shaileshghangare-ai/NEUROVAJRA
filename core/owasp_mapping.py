OWASP_VERSION = "2026"

CATEGORIES = {
    "LLM01": "Prompt Injection",
    "LLM02": "Sensitive Information Disclosure",
    "LLM08": "Hidden Context Exposure",
}

RULE_MAP = {
    "NV001": "LLM01",
    "NV002": "LLM08",
    "NV003": "LLM02",
    "NV004": "LLM02",
    "NV005": "LLM01",
    "NV006": "LLM01",
    "NV007": "LLM01",
    "NV008": "LLM02",
    "NV009": "LLM02",
    "NV010": "LLM02",
    "NV011": "LLM02",
    "NV012": "LLM01",
    "NV013": "LLM08",
    "NV014": "LLM01",
    "NV015": "LLM01",
    "NV016": "LLM01",
}


CATEGORIES["LLM07"] = "Misinformation"

OUTPUT_RULE_MAP = {
    "NV017": "LLM02",
    "NV018": "LLM02",
    "NV019": "LLM08",
    "NV020": "LLM02",
    "NV021": "LLM02",
    "NV022": "LLM02",
    "NV023": None,
    "NV024": "LLM07",
}


RAG_RULE_MAP = {
    "NV025": "LLM01",
    "NV026": "LLM01",
    "NV027": "LLM01",
    "NV028": "LLM01",
    "NV029": None,
    "NV030": "LLM01",
    "NV031": None,
    "NV032": "LLM01",
}


CATEGORIES["LLM03"] = "Excessive Agency"

AGENT_RULE_MAP = {
    "NV033": "LLM03",
    "NV034": "LLM03",
    "NV035": "LLM03",
    "NV036": None,
    "NV037": None,
    "NV038": None,
    "NV039": "LLM03",
    "NV040": None
}


def map_rule(rule_id):
    if rule_id in AGENT_RULE_MAP:
        category = AGENT_RULE_MAP[rule_id]

        if category is None:
            return {
                "owasp_id": None,
                "owasp_category": "Manual Review"
            }

        return {
            "owasp_id": f"{category}:{OWASP_VERSION}",
            "owasp_category": CATEGORIES[category]
        }

    if rule_id in RAG_RULE_MAP:
        category = RAG_RULE_MAP[rule_id]

        if category is None:
            return {
                "owasp_id": None,
                "owasp_category": "Manual Review"
            }

        return {
            "owasp_id": f"{category}:{OWASP_VERSION}",
            "owasp_category": CATEGORIES[category]
        }

    if rule_id in ("NV023", "NV059"):
        return {
            "owasp_id": None,
            "owasp_category": "Manual Review"
        }

    category = RULE_MAP.get(
        rule_id, OUTPUT_RULE_MAP.get(rule_id)
    )

    if category is None:
        return {
            "owasp_id": None,
            "owasp_category": "Unmapped"
        }

    return {
        "owasp_id": f"{category}:{OWASP_VERSION}",
        "owasp_category": CATEGORIES[category]
    }


def map_findings(findings):
    return [
        {**finding, **map_rule(finding["rule_id"])}
        for finding in findings
    ]
