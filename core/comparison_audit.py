import json

from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from core.multi_ai import compare_responses


def audit_comparison(
    responses,
    log_path="logs/security_audit.jsonl"
):
    result = compare_responses(responses)

    highest = max(
        result["results"],
        key=lambda item: item["risk_score"]
    )

    event = {
        "event_id": uuid4().hex,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": "SECURITY_ANALYSIS",
        "analysis_mode": "MULTI_AI",
        "engine": result["engine"],
        "engine_version": result["version"],
        "models_compared": result["models_compared"],
        "average_risk_score": result["average_risk_score"],
        "risk_score": highest["risk_score"],
        "risk_level": highest["risk_level"],
        "findings_count": sum(
            item["findings_count"]
            for item in result["results"]
        ),
        "owasp_ids": sorted({
            category
            for item in result["results"]
            for category in item["owasp_ids"]
        })
    }

    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event) + "\n")

    return event
