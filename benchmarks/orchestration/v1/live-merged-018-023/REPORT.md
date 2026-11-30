# Orchestration benchmark: single workflow vs. specialists

- Benchmark: orch-bench-v1.0.0
- Dataset: evals-v1.3.0
- Commit: 2f252005e04de43055b0281a1827d38cb9bd103f
- Mode: live (provider gemini, model gemini/gemini-3.5-flash-lite); hosted-model numbers: recorded below
- Prompt versions: single 6f3fa74b139d, specialists d47975574069
- Sample size: 42 workflow cases, each run once per orchestration

| Metric | Single workflow | Specialists |
|---|---|---|
| Live outcome success (D-018 rubric) | 40/41 | 37/41 |
| Mock-trajectory expectations met | 4/42 | 6/42 |
| Supported findings (citation check) | 100.0% | 86.6% |
| Model calls per run (mean) | 1.88 | 2.83 |
| Tool calls per run (mean) | 1.71 | 1.91 |
| Tokens per run (mean, reported) | 1401 | 1472 |
| Latency p50 / p95 (ms, local) | 8016 / 18830 | 11866 / 12764 |
| Reported usage cost (USD) | 0.060906 | 0.061460 |

**Recommendation: keep_single_workflow.** Specialists reached 37/41 live outcomes vs 40/41, so they do not measurably win; they cost 2.83 model calls and 1472 tokens per run vs 1.88 and 1401.

Cases where the orchestrations differ: normal-02 (single pass, specialists fail), normal-07 (single pass, specialists fail), normal-09 (single pass, specialists fail), multi-08 (single pass, specialists fail), missing-02 (single fail, specialists pass).

## Limitations

- Live workflow cases run once per orchestration; scripted mock expectations may fail and are not a model-quality rubric.
- Costs use reported tokens at bundled LiteLLM rates, not provider invoices. Reservations include uncertain failed calls and are not refunded.
- Gateway/reliability scenarios are excluded, as in the mock benchmark.
- One shared batch cap covers both orchestrations; budget exhaustion can leave later cases unexecuted, so compare the recorded failures too.
