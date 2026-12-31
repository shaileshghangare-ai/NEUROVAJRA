import csv
import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from core.engine import analyze_by_mode


def generate_reports(text, output_dir="reports", *, mode="PROMPT"):
    result = analyze_by_mode(text, mode)

    timestamp = datetime.now(timezone.utc)
    report_id = uuid4().hex

    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)

    report = {
        "report_id": report_id,
        "generated_at": timestamp.isoformat(),
        "engine": result["engine"],
        "engine_version": result["version"],
        "analysis_mode": mode,
        "owasp_version": result["owasp_version"],
        "risk_level": result["risk_level"],
        "risk_score": result["risk_score"],
        "findings_count": len(result["findings"]),
        "findings": result["findings"],
        "disclaimer": "Heuristic indicators, not confirmed vulnerabilities."
    }

    json_path = folder / f"NEUROVAJRA_{report_id}.json"
    csv_path = folder / f"NEUROVAJRA_{report_id}.csv"

    created = []
    try:
        with json_path.open("x", encoding="utf-8") as file:
            created.append(json_path)
            json.dump(report, file, indent=4, ensure_ascii=False)

        columns = [
            "report_id", "generated_at", "analysis_mode", "risk_level",
            "risk_score", "findings_count", "rule_id",
            "category", "score", "owasp_id", "owasp_category"
        ]

        with csv_path.open("x", encoding="utf-8-sig", newline="") as file:
            created.append(csv_path)
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()

            for finding in report["findings"] or [{}]:
                writer.writerow({
                    "report_id": report_id,
                    "generated_at": report["generated_at"],
                    "analysis_mode": mode,
                    "risk_level": report["risk_level"],
                    "risk_score": report["risk_score"],
                    "findings_count": report["findings_count"],
                    **finding
                })

    except BaseException as error:
        # Only remove files exclusively created by this export.
        for path in reversed(created):
            try:
                path.unlink(missing_ok=True)
            except OSError as cleanup_error:
                error.add_note(f"Could not remove {path.name}: {cleanup_error}")
        raise

    return {
        "json": str(json_path),
        "csv": str(csv_path)
    }
