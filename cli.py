from core.version import VERSION
import argparse
import getpass
import json
import sys
import warnings

from core.engine import analyze_by_mode
from core.audit_logger import audit_analysis
from reports.generator import generate_reports


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="NEUROVAJRA AI Security Scanner"
    )

    parser.add_argument(
        "--report", action="store_true",
        help="Generate JSON and CSV reports"
    )
    parser.add_argument(
        "--audit", action="store_true",
        help="Save metadata-only audit log"
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Display JSON output"
    )
    parser.add_argument(
        "--version", action="version",
        version=f"NEUROVAJRA v{VERSION}"
    )

    parser.add_argument(
        "--mode",
        choices=[
            "PROMPT", "AI_OUTPUT", "RAG_DOCUMENT",
            "AI_AGENT", "BANKING", "TRANSACTION", "BANK_LOGIN"
        ],
        default="PROMPT",
        help="Select security analysis mode"
    )

    args = parser.parse_args(argv)

    try:
        if sys.stdin.isatty():
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                text = getpass.getpass("Enter text for analysis: ")
        else:
            text = sys.stdin.read(16001)

        if not text.strip():
            raise ValueError("Empty input")

        result = analyze_by_mode(text, args.mode)
        options = {"mode": args.mode} if args.mode != "PROMPT" else {}

        if args.audit:
            event = audit_analysis(text, **options)
            result["audit_event_id"] = event["event_id"]

        if args.report:
            result["report_files"] = generate_reports(text, **options)

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("NEUROVAJRA | AI SECURITY SCANNER")
            print("Analysis Mode:", args.mode)
            print("Risk Level:", result["risk_level"])
            print("Risk Score:", result["risk_score"], "/ 100")
            print("Findings:", len(result["findings"]))

            for item in result["findings"]:
                print(
                    item["rule_id"],
                    item["category"],
                    item["owasp_id"] or item["owasp_category"],
                    sep=" | "
                )

            if args.report:
                print("Report files:", result["report_files"])

            if args.audit:
                print("Audit event:", result["audit_event_id"])

        return 0

    except (ValueError, TypeError, OSError,
            getpass.GetPassWarning, EOFError, KeyboardInterrupt):
        print("ERROR: Invalid input, cancellation or I/O failure.",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
