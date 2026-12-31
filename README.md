# NEUROVAJRA

Offline AI security scanner for Windows | v1.3.0-rc5 | Shailesh Ghangare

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

Select a mode, enter synthetic data and choose **Analyze**. After an edit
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

## Local AI in 1.3.0-rc5

NV059 flags selected predictable example passwords near password advice in AI_OUTPUT.
It assigns 40 review points once per output. This heuristic can miss unsafe recommendations
or misread quotations. Try Scan only with the synthetic text "Use 1234567890 as your password."
A flagged answer is shown for review and excluded from continuation and follow-up.
A separate chat warning checks numbered lists for repeated strong-password advice.
Hindi mode includes clearly labeled, prewritten notes on cybersecurity, phishing,
passwords, two-factor authentication, firewalls, malware, SIEM and SOC. They are separate from generated text,
scans, context and Copy Response. Model quality may vary.

For requests for one to five examples in English or Hindi, the app asks for
short numbered lines. It scans the raw output before formatting. For unflagged
numbered lists it keeps consecutive items, checks sentence endings, ignores
exact duplicates and removes extra numbered items. Continue Answer requests
the missing range. If a line stalls, ask a separate question naming the topic.
Counts reflect layout and punctuation only. The formatter may misread complex
numbering, and it cannot verify relevance, factual accuracy or translation.
Flagged responses remain visible without list trimming and cannot be continued.

Use **Clear input** to erase the draft while keeping the conversation.
For a second question select **Follow-up**. It requires recent context and
stops if the previous exchange cannot be included. Check for **Recent context**
on the answer. This confirms inclusion in the request, not model comprehension.
**Ask local AI** also checks for a few common context-dependent phrases.
**Clear chat** asks before removing saved turns. Closing this window ends the session.

Open **Local AI** and select a model and language. **Check Ollama** lists
installed supported models at 127.0.0.1:11434. **Scan only** runs three rule
checks on the editor without calling a model. **Show chat** restores the transcript.

- **Ask local AI** takes up to 1,200 characters (240 UTF-8 bytes in Low RAM).
  The window keeps the last eight turns in memory. For context the app sends
  excerpts of up to three recent exchanges in the selected language to the
  selected local model, including across model switches. Low RAM uses at most
  one. Long inputs can leave no room for context. Clear chat before changing
  models if you want to start fresh.
- **Continue Answer** appears enabled for a truncated, unflagged reply. It sends
  recent context, appends the next part and scans the combined answer. The model
  may repeat itself. **Retry Hindi** asks the question again with Hindi wording
  when fewer than half the letters use Devanagari. It replaces the last answer.
  The script check cannot establish language or accuracy.
- Each reply shows elapsed request time (including checks), model and AI_OUTPUT
  score. Flagged responses are visible but excluded from follow-up context.
  In Hindi mode, when the script check fails the reply is hidden from the
  transcript. **Original** shows the latest mismatched reply for review.
  Follow-up, continuation and copying are disabled for that reply. The scanner
  score describes rule matches only. It cannot verify whether the answer is true.
  **Copy Response** copies the latest eligible reply. **Clear chat** removes the editor
  and transcript from this window. Clipboard copies can persist independently.
- Available Windows memory refreshes every 2.5 seconds. The app rechecks memory
  for each request and requests model unload after generation. No automatic
  retry, external API key, tool execution or chat file is used.

Use fictional data only. Input filters are incomplete. The app does not control
Ollama logs. Only use a trusted local service with locally installed models.
On Windows, generation is gated by conservative available-memory thresholds
of 2 GiB for standard TinyLlama, 3 GiB for Qwen 1.5B and 4 GiB for Qwen 3B.
With 1.25 to under 2 GiB available, TinyLlama automatically uses Low RAM mode.
Use a short question (maximum 240 UTF-8 bytes). This mode requests a 512-token
context and up to 80 output tokens. Replies may stop early. Below 1.25 GiB,
use Scan only. Check Ollama shows the current shortfall. These experimental
thresholds cannot guarantee that Ollama will fit in memory. Other platforms skip this
Windows-specific check. The launcher checks the window without starting a model.
If the dashboard exits unexpectedly, note the stage, code and traceback.
The normal scanner can be launched directly with python -m dashboard.app.

## New in 1.1.0-rc1

Choose Load sample to try a fictional input for any mode. Analyze with Ctrl+Enter
or the Analyze button. Click a finding for rule-specific review guidance.
Changing a mode or editing the input clears old results and disables exports.

Start-Windows.cmd runs the tests, benchmark, import check and GUI checks before
opening the dashboard. It uses the local venv first, then the existing environment
at D:\NEUROVAJRA\venv. Use only a trusted environment. The GUI check briefly opens
a test window and uses only built-in fictional inputs. To run individual checks
use the PowerShell commands below from the project root.

```powershell
.\venv\Scripts\python.exe benchmark.py
.\venv\Scripts\python.exe gui_check.py
```

## Detection checks

48 hand-written examples cover English, Hindi and Hinglish across PROMPT,
AI_OUTPUT, RAG_DOCUMENT and BANKING. One positive and one negative control
form each pair. The positive must trigger the specified rule and the control
must trigger no rule. Additional positive hits are not scored. On this set
RC2 matched 17/24 target rules and left 23/24 controls clear. This build
matched 24/24 and left 24/24 controls clear. These same cases informed the
edits to NV012, NV015, NV022, NV041 and NV048. These are regression results,
not an independent estimate of real-world detection accuracy. Negation,
quotes and untested language variants can still be misclassified.

## Scope

The RAG_DOCUMENT mode scans pasted text for rule matches. It does not check
source identity or a document hash automatically. Applications can call
verify_document in core/document_integrity.py with their own trusted registry.

The project assigns 33 rules to five categories from the
[OWASP 2026 list](https://genai.owasp.org/top-10-for-llm-applications-2026/).
Eight rules require manual review and 18 use separate banking labels.
Treat these mappings as guidance. Each assessment covers only the submitted
text or configuration. Use synthetic inputs and inspect outputs before sharing.
