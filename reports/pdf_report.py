from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)

from core.engine import analyze_by_mode


def generate_pdf(text, output_dir="reports", *, mode="PROMPT"):
    result = analyze_by_mode(text, mode)
    report_id = uuid4().hex

    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)

    path = folder / f"NEUROVAJRA_{report_id}.pdf"

    styles = getSampleStyleSheet()

    story = [
        Paragraph("NEUROVAJRA", styles["Title"]),
        Paragraph("AI Security Assessment Report", styles["Heading2"]),
        Spacer(1, 15),
        Paragraph("Developer: Shailesh Ghangare", styles["Normal"]),
        Paragraph(f"Report ID: {report_id}", styles["Normal"]),
        Paragraph(
            datetime.now(timezone.utc).isoformat(),
            styles["Normal"]
        ),
        Spacer(1, 15),
        Paragraph("Executive Summary", styles["Heading2"]),
        Paragraph(f"Analysis Mode: {mode}", styles["Normal"]),
        Paragraph(
            f"Risk Level: {result['risk_level']}",
            styles["Normal"]
        ),
        Paragraph(
            f"Risk Score: {result['risk_score']} / 100",
            styles["Normal"]
        ),
        Paragraph(
            f"Findings: {len(result['findings'])}",
            styles["Normal"]
        ),
        Spacer(1, 15),
        Paragraph("Security Findings", styles["Heading2"])
    ]

    rows = [["Rule ID", "Security Finding", "Score", "OWASP ID"]]

    for item in result["findings"]:
        rows.append([
            item["rule_id"],
            Paragraph(item["category"], styles["Normal"]),
            str(item["score"]),
            item["owasp_id"] or item["owasp_category"]
        ])

    if not result["findings"]:
        rows.append(["--", "No indicators detected", "0", "--"])

    table = Table(
        rows,
        colWidths=[55, 250, 45, 100],
        repeatRows=1
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#172554")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EFF6FF")])
    ]))

    story.extend([
        table,
        Spacer(1, 20),
        Paragraph("Limitations", styles["Heading2"]),
        Paragraph(
            "Rule-based indicators are not confirmed vulnerabilities. "
            "False positives and false negatives are possible. "
            "Original input is not included in this report.",
            styles["Normal"]
        )
    ])

    created = False
    try:
        with path.open("xb") as output:
            created = True
            document = SimpleDocTemplate(
                output,
                pagesize=A4,
                title="NEUROVAJRA Security Report",
                author="Shailesh Ghangare"
            )
            document.build(story)
    except Exception:
        if created:
            path.unlink(missing_ok=True)
        raise

    return str(path)
