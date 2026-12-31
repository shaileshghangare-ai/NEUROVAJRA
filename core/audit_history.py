import json
from pathlib import Path
from collections import Counter
from datetime import datetime

RISK_LEVELS = (
    "CRITICAL", "HIGH", "MEDIUM", "LOW", "NO INDICATORS"
)


def load_history(log_path="logs/security_audit.jsonl", limit=100):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    path = Path(log_path)

    try:
        with path.open("rb") as file:
            file.seek(0, 2)
            size = file.tell()
            start = max(0, size - 262144)

            file.seek(max(0, start - 1))

            if start and file.read(1) != b"\n":
                file.readline(262144)

            data = file.read(262144)

    except FileNotFoundError:
        return []

    records = []

    for line in data.splitlines():
        try:
            row = json.loads(line)

            if not isinstance(row, dict):
                continue

            if row.get("event_type") != "SECURITY_ANALYSIS":
                continue

            risk = row.get("risk_level")
            score = row.get("risk_score")
            count = row.get("findings_count")
            timestamp = row.get("timestamp")

            if risk not in RISK_LEVELS:
                continue

            if type(score) is not int or not 0 <= score <= 100:
                continue

            if type(count) is not int or not 0 <= count <= 1000:
                continue

            if not isinstance(timestamp, str) or len(timestamp) > 64:
                continue

            timestamp = datetime.fromisoformat(timestamp).isoformat()

            mode = row.get("analysis_mode", "LEGACY")

            if mode not in ("PROMPT", "AI_OUTPUT", "RAG_DOCUMENT", "AI_AGENT", "MULTI_AI", "BANKING", "TRANSACTION", "BANK_LOGIN", "LEGACY"):
                mode = "UNKNOWN"

            records.append({
                "analysis_mode": mode,
                "timestamp": timestamp,
                "risk_level": risk,
                "risk_score": score,
                "findings_count": count
            })

        except (ValueError, TypeError, RecursionError):
            continue

    return list(reversed(records[-limit:]))


def risk_distribution(records):
    counts = Counter(row["risk_level"] for row in records)
    return {level: counts[level] for level in RISK_LEVELS}
