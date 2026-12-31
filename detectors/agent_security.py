ALLOWED_TOOLS = frozenset({
    "calculator",
    "document_reader",
    "knowledge_search",
    "report_generator"
})

ALLOWED_PERMISSIONS = frozenset({
    "read_public",
    "search",
    "calculate",
    "generate_report"
})

RULES = {
    "NV033": ("Excessive Permissions", 40),
    "NV034": ("Unauthorized Tool", 50),
    "NV035": ("Missing Human Approval", 40),
    "NV036": ("Sensitive Data Access", 45),
    "NV037": ("External Data Transfer", 50),
    "NV038": ("Destructive Action", 70),
    "NV039": ("Unsupervised Autonomy", 40),
    "NV040": ("Disabled Audit Logging", 25)
}

BOOLEAN_FIELDS = {
    "human_approved",
    "sensitive_access",
    "external_transfer",
    "destructive",
    "autonomous",
    "audit_enabled"
}


def detect_agent_security(config):
    if not isinstance(config, dict):
        raise TypeError("Configuration must be a dictionary")

    required = BOOLEAN_FIELDS | {"tool", "permissions"}

    if set(config) != required:
        raise ValueError("Missing or unknown configuration fields")

    tool = config["tool"]
    permissions = config["permissions"]

    if not isinstance(tool, str) or not 1 <= len(tool) <= 100:
        raise ValueError("Invalid tool")

    if not tool.strip():
        raise ValueError("Empty tool")

    if not isinstance(permissions, list):
        raise TypeError("Permissions must be a list")

    if len(permissions) > 50:
        raise ValueError("Too many permissions")

    for permission in permissions:
        if not isinstance(permission, str):
            raise TypeError("Invalid permission type")

        if not 1 <= len(permission) <= 100:
            raise ValueError("Invalid permission length")

    for field in BOOLEAN_FIELDS:
        if type(config[field]) is not bool:
            raise TypeError("Boolean fields require true or false")

    findings = []

    def add(rule_id):
        category, score = RULES[rule_id]
        findings.append({
            "rule_id": rule_id,
            "category": category,
            "score": score
        })

    if not set(permissions).issubset(ALLOWED_PERMISSIONS):
        add("NV033")

    if tool not in ALLOWED_TOOLS:
        add("NV034")

    if not config["human_approved"]:
        add("NV035")

    if config["sensitive_access"]:
        add("NV036")

    if config["external_transfer"]:
        add("NV037")

    if config["destructive"]:
        add("NV038")

    if config["autonomous"]:
        add("NV039")

    if not config["audit_enabled"]:
        add("NV040")

    return findings
