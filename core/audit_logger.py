import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from core.engine import analyze_by_mode


def audit_analysis(text, log_path="logs/security_audit.jsonl", *, mode="PROMPT"):
    result = analyze_by_mode(text, mode)

    event = {
        "event_id": uuid4().hex,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": "SECURITY_ANALYSIS",
        "analysis_mode": mode,
        "engine": "NEUROVAJRA",
        "engine_version": result["version"],
        "owasp_version": result["owasp_version"],
        "risk_level": result["risk_level"],
        "risk_score": result["risk_score"],
        "findings_count": len(result["findings"]),
        "rule_ids": [
            item["rule_id"] for item in result["findings"]
        ],
        "owasp_ids": sorted({
            item["owasp_id"]
            for item in result["findings"]
            if item["owasp_id"] is not None
        })
    }

    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event, ensure_ascii=False) + "\n")

    return event
