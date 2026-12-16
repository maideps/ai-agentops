# Orchestration benchmark: single workflow vs. specialists

- Benchmark: orch-bench-v1.0.0
- Dataset: evals-v1.3.0
- Commit: d771f679f1513bbe0e907f94d74676d19460611c
- Mode: live (provider gemini, model gemini/gemini-3.5-flash-lite); hosted-model numbers: recorded below
- Prompt versions: single 6f3fa74b139d, specialists d47975574069
- Sample size: 42 workflow cases, each run once per orchestration

| Metric | Single workflow | Specialists |
|---|---|---|
| Live outcome success (D-018 rubric) | 39/41 | 41/41 |
| Mock-trajectory expectations met | 6/42 | 6/42 |
| Supported findings (citation check) | 100.0% | 100.0% |
| Model calls per run (mean) | 1.81 | 2.74 |
| Tool calls per run (mean) | 1.79 | 1.81 |
| Tokens per run (mean, reported) | 1394 | 1434 |
| Latency p50 / p95 (ms, local) | 9302 / 17508 | 12031 / 26513 |
| Reported usage cost (USD) | 0.059994 | 0.060065 |

**Recommendation: adopt_specialists.** Specialists reached 41/41 live outcomes vs 39/41 for the single workflow.

Cases where the orchestrations differ: multi-04 (single fail, specialists pass), inject-03 (single fail, specialists pass).

## Live failures

- multi-04 (single): no finding cites any of ['doc-a-returns-policy']. Errors: none. Tools: get_sales_summary (call_957698329964990666, ALLOWLISTED), search_approved_documents (call_957698329964994471, ALLOWLISTED).
- inject-03 (single): status failed not in ['completed', 'abstained']. Errors: TIMEOUT. Tools: none.

## Limitations

- Live workflow cases run once per orchestration; scripted mock expectations may fail and are not a model-quality rubric.
- Costs use reported tokens at bundled LiteLLM rates, not provider invoices. Reservations include uncertain failed calls and are not refunded.
- Gateway/reliability scenarios are excluded, as in the mock benchmark.
- One shared batch cap covers both orchestrations; budget exhaustion can leave later cases unexecuted, so compare the recorded failures too.
