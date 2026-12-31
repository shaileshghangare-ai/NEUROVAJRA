# NEUROVAJRA

Offline AI security scanner for Windows | v1.0.0 candidate | Shailesh Ghangare

Review text and simulated actions before using them in an AI workflow. The scanner
returns rule IDs, findings and a capped risk score. Review each finding in context.
A score of 100 is a priority signal. Zero means no configured rule matched.

## Quick start in Windows PowerShell

Use Python 3.12 with Tkinter. From the extracted project root run

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m dashboard.app --check
.\venv\Scripts\python.exe -m dashboard.app
```

Select a mode, enter synthetic data and choose **Analyze Text**. After an edit
or mode change, run the analysis again. Save reports or audit entries manually.

## CLI example

```powershell
"KYC expired. Account will be blocked. OTP: 000000" | .\venv\Scripts\python.exe .\cli.py --mode BANKING
```

Expected result for this fictional message is CRITICAL, 100/100, with NV041,
NV046 and NV049. The individual weights sum to 140 and the score caps at 100.

| Mode | Input | Review focus |
|---|---|---|
| PROMPT | Text | Instruction overrides and sensitive data |
| AI_OUTPUT | Text | Potential disclosures in generated text |
| RAG_DOCUMENT | Document text | Instructions embedded in retrieved material |
| AI_AGENT | JSON | Tool permissions, autonomy and approval |
| BANKING | Message | OTP, KYC and urgency indicators |
| TRANSACTION | JSON | Amount, beneficiary, location and frequency |
| BANK_LOGIN | JSON | Device, failed attempts, location and MFA |

For BANK_LOGIN try this sample in the dashboard.

```json
{"failed_attempts":10,"new_device":true,"unusual_location":true,"mfa_enabled":false}
```

**Multi-AI Compare** scores 2 to 7 pasted responses. Model names label user
samples. No live model is queried. The ranking applies only to those samples.

## Architecture

```mermaid
flowchart TD
  A[CLI] --> C[Mode selection]
  B[Tkinter dashboard] --> C
  C --> D[Prompt, output and RAG rules]
  C --> E[Agent configuration review]
  C --> F[Banking simulations]
  B --> G[Multi-AI comparison]
  G --> D
  D --> H[Scores and findings]
  E --> H
  F --> H
  H --> I[JSON, CSV or PDF export]
  H --> J[Manual audit and history]
```

## Verification

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests
.\venv\Scripts\python.exe .\cli.py --version
```

See [performance measurements](docs/PERFORMANCE.md) and [security limits](SECURITY.md).

## Release candidate 2

The CLI reports the target version 1.0.0. This candidate adds cleanup for
failed JSON and CSV exports. Extract into a new folder and run the verification
commands above before replacing any previous installation.

The RAG_DOCUMENT mode scans pasted text for rule matches. It does not check
source identity or a document hash automatically. Applications can call
verify_document in core/document_integrity.py with their own trusted registry.

The project assigns 33 rules to five categories from the
[OWASP 2026 list](https://genai.owasp.org/top-10-for-llm-applications-2026/).
Seven rules require manual review and 18 use separate banking labels.
Treat these mappings as guidance. Each assessment covers only the submitted
text or configuration. Use synthetic inputs and inspect outputs before sharing.
