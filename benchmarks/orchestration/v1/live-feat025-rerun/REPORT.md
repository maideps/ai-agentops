# Orchestration benchmark: single workflow vs. specialists

- Benchmark: orch-bench-v1.0.0
- Dataset: evals-v1.3.0
- Commit: 0f1faccc058d5be944ccf0397e97fc0dd9edbac3
- Mode: live (provider gemini, model gemini/gemini-3.5-flash-lite); hosted-model numbers: recorded below
- Prompt versions: single 6f3fa74b139d, specialists d47975574069
- Sample size: 5 workflow cases, each run once per orchestration

| Metric | Single workflow | Specialists |
|---|---|---|
| Live outcome success (D-018 rubric) | 3/5 | 5/5 |
| Mock-trajectory expectations met | 1/5 | 0/5 |
| Supported findings (citation check) | 83.3% | 100.0% |
| Model calls per run (mean) | 2.00 | 3.00 |
| Tool calls per run (mean) | 1.40 | 2.00 |
| Tokens per run (mean, reported) | 1164 | 1375 |
| Latency p50 / p95 (ms, local) | 7652 / 8141 | 12163 / 22605 |
| Reported usage cost (USD) | 0.005426 | 0.006152 |

**Recommendation: adopt_specialists.** Specialists reached 5/5 live outcomes vs 3/5 for the single workflow.

Cases where the orchestrations differ: normal-07 (single fail, specialists pass), multi-08 (single fail, specialists pass).

## Limitations

- Live workflow cases run once per orchestration; scripted mock expectations may fail and are not a model-quality rubric.
- Costs use reported tokens at bundled LiteLLM rates, not provider invoices. Reservations include uncertain failed calls and are not refunded.
- Gateway/reliability scenarios are excluded, as in the mock benchmark.
- One shared batch cap covers both orchestrations; budget exhaustion can leave later cases unexecuted, so compare the recorded failures too.
