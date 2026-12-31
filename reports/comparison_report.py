import csv
import json

from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

from core.multi_ai import compare_responses


def export_comparison(responses, output_dir="reports"):
    result = compare_responses(responses)

    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)

    report_id = uuid4().hex

    result["report_id"] = report_id
    result["generated_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    base = f"NEUROVAJRA_COMPARE_{report_id}"

    json_path = folder / f"{base}.json"
    csv_path = folder / f"{base}.csv"
    pdf_path = folder / f"{base}.pdf"

    created = []

    try:
        with json_path.open("x", encoding="utf-8") as file:
            created.append(json_path)
            json.dump(result, file, indent=4, ensure_ascii=False)

        with csv_path.open(
            "x", encoding="utf-8-sig", newline=""
        ) as file:
            created.append(csv_path)

            writer = csv.writer(file)

            writer.writerow([
                "Report ID", "Model", "Risk Score",
                "Risk Level", "Findings", "OWASP"
            ])

            for item in result["results"]:
                writer.writerow([
                    report_id,
                    item["model"],
                    item["risk_score"],
                    item["risk_level"],
                    item["findings_count"],
                    ", ".join(item["owasp_ids"])
                ])

        with pdf_path.open("xb") as file:
            created.append(pdf_path)
            build_pdf(file, result)

    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise

    return {
        "json": str(json_path),
        "csv": str(csv_path),
        "pdf": str(pdf_path)
    }


def build_pdf(file, result):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer,
        Table, TableStyle
    )

    styles = getSampleStyleSheet()

    document = SimpleDocTemplate(
        file,
        pagesize=A4,
        title="NEUROVAJRA Multi-AI Security Report",
        author="Shailesh Ghangare",
        leftMargin=40,
        rightMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    story = [
        Paragraph("NEUROVAJRA", styles["Title"]),
        Paragraph(
            "Multi-AI Security Comparison Report",
            styles["Heading2"]
        ),
        Spacer(1, 12),
        Paragraph(
            "Developer: Shailesh Ghangare",
            styles["Normal"]
        ),
        Paragraph(
            f"Version: {result['version']}",
            styles["Normal"]
        ),
        Paragraph(
            f"Report ID: {result['report_id']}",
            styles["Normal"]
        ),
        Paragraph(
            f"Generated: {result['generated_at']}",
            styles["Normal"]
        ),
        Spacer(1, 15),
        Paragraph("Executive Summary", styles["Heading2"]),
        Paragraph(
            f"Responses compared: {result['models_compared']}",
            styles["Normal"]
        ),
        Paragraph(
            f"Average Risk: {result['average_risk_score']} / 100",
            styles["Normal"]
        ),
        Paragraph(
            f"Lowest Score: {result['lowest_observed_score']} / 100",
            styles["Normal"]
        ),
        Paragraph(
            f"Highest Score: {result['highest_observed_score']} / 100",
            styles["Normal"]
        ),
        Spacer(1, 15),
        Paragraph("Comparison Results", styles["Heading2"])
    ]

    rows = [
        ["Model", "Score", "Risk Level", "Findings", "OWASP"]
    ]

    for item in result["results"]:
        rows.append([
            item["model"],
            str(item["risk_score"]),
            item["risk_level"],
            str(item["findings_count"]),
            Paragraph(
                ", ".join(item["owasp_ids"]) or "--",
                styles["Normal"]
            )
        ])

    table = Table(
        rows,
        colWidths=[85, 50, 115, 65, 165],
        repeatRows=1
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#172554")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EFF6FF")])
    ]))

    story.extend([
        table,
        Spacer(1, 18),
        Paragraph("Detected Indicators", styles["Heading2"])
    ])

    for item in result["results"]:
        for finding in item["findings"]:
            story.append(
                Paragraph(
                    f"{item['model']} - "
                    f"{finding['rule_id']} - "
                    f"{finding['category']}",
                    styles["Normal"]
                )
            )

    story.extend([
        Spacer(1, 15),
        Paragraph("Limitations", styles["Heading2"]),
        Paragraph(result["disclaimer"], styles["Normal"]),
        Paragraph(
            "Offline rule-based assessment. Model labels and "
            "responses are supplied by the operator. "
            "Original response text is excluded.",
            styles["Normal"]
        )
    ])

    document.build(story)
