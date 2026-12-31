# Performance baseline for v0.9.0

Developer measurements on Windows, 30 December 2026. Each row covers 10 warmup
calls and 1,000 timed calls on one repeated synthetic input. Multi-AI used five
responses per call. Measurements exclude dashboard rendering and report export.

| Mode | Mean ms | P95 ms |
|---|---:|---:|
| PROMPT | 0.0226 | 0.0462 |
| AI_OUTPUT | 0.0191 | 0.0287 |
| RAG_DOCUMENT | 0.0200 | 0.0217 |
| AI_AGENT | 0.0076 | 0.0083 |
| BANKING | 0.0142 | 0.0156 |
| TRANSACTION | 0.0058 | 0.0064 |
| BANK_LOGIN | 0.0053 | 0.0057 |
| MULTI_AI | 0.0589 | 0.0669 |

A separate 16,000-character prompt took 2.893 ms in one run.

| Dashboard stage | Working set MiB | Private MiB | Handles |
|---|---:|---:|---:|
| Idle | 28.89 | 13.55 | 223 |
| Active | 25.80 | 13.89 | 233 |
| After cleanup | 24.29 | 13.89 | 233 |

Peak working set was 29.49 MiB. All three snapshots showed a responsive window.
Ten additional handles remained. Repeat longer open/close cycles to investigate
growth. This short run cannot establish leak freedom or production capacity.
