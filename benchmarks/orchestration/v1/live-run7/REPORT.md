# Orchestration benchmark: single workflow vs. specialists

- Benchmark: orch-bench-v1.0.0
- Dataset: evals-v1.3.0
- Commit: 944778671610bf3c5465a04c41104639fd7f4ff5
- Mode: live (provider gemini, model gemini/gemini-3.5-flash-lite); hosted-model numbers: recorded below
- Prompt versions: single 6f3fa74b139d, specialists d47975574069
- Sample size: 42 workflow cases, each run once per orchestration

| Metric | Single workflow | Specialists |
|---|---|---|
| Live outcome success (D-018 rubric) | 40/41 | 41/41 |
| Mock-trajectory expectations met | 9/42 | 5/42 |
| Supported findings (citation check) | 100.0% | 100.0% |
| Model calls per run (mean) | 1.79 | 2.74 |
| Tool calls per run (mean) | 1.52 | 1.81 |
| Tokens per run (mean, reported) | 1305 | 1449 |
| Latency p50 / p95 (ms, local) | 7807 / 12444 | 12149 / 21329 |
| Reported usage cost (USD) | 0.056592 | 0.061566 |

**Recommendation: adopt_specialists.** Specialists reached 41/41 live outcomes vs 40/41 for the single workflow.

Cases where the orchestrations differ: multi-07 (single fail, specialists pass).

## Limitations

- Live workflow cases run once per orchestration; scripted mock expectations may fail and are not a model-quality rubric.
- Costs use reported tokens at bundled LiteLLM rates, not provider invoices. Reservations include uncertain failed calls and are not refunded.
- Gateway/reliability scenarios are excluded, as in the mock benchmark.
- One shared batch cap covers both orchestrations; budget exhaustion can leave later cases unexecuted, so compare the recorded failures too.
