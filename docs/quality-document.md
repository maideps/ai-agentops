# Quality Document

Rate each module on a scale of A (excellent) / B (good) / C (acceptable) / D (needs work) / F (failing).

## Modules

| Module | Test Coverage | Type Safety | Documentation | Arch Compliance | Performance |
|---|---|---|---|---|---|
| apps/api/agentops_api (settings, logging, health, app factory) | B | A | B | A | B |
| testsuite/conftest.py (network guard, env isolation) | B | A | B | A | A |
| packages/core/agentops_core/llm (contracts, errors, registry, gateway) | A | A | B | A | B |
| packages/llm/agentops_llm (mock, LiteLLM adapter, selection, test stub) | B | B | B | A | B |
| packages/data/agentops_data (migrations, seed, typed tenant-scoped reads, CLI) | A | A | B | A | B |
| docker-compose.yml + infra/postgres/init (Postgres 17, pgvector, roles) | B | n/a | B | A | B |
| packages/agents/agentops_agents (graph, tools, policy, run detail, CLI) | A | A | B | A | B |
| testsuite/acceptance/feat_018 (captured policy-report requests and real workflow paths) | B | A | B | A | B |
| packages/retrieval/agentops_retrieval (hashing embedder, indexing, search, CLI) | B | A | B | A | B |
| packages/retrieval/agentops_retrieval.benchmark + datasets/retrieval/v1 | B | A | B | A | B |
| datasets/retrieval/stress-v2 + testsuite/acceptance/feat_016 | B | A | B | A | B |
| packages/retrieval/agentops_retrieval.comparison + testsuite/acceptance/feat_020 | B | A | B | A | B |
| packages/tools/agentops_tools (read tools, gateway, approvals, registry, recovery, ticket service, MCP server, CLI) | A | A | B | A | B |
| packages/telemetry/agentops_telemetry (tracing, redaction, Langfuse export) | A | A | B | A | B |
| packages/evals/agentops_evals + datasets/evals/v1 (corpus, runner, scenarios, faults, benchmark) | A | A | B | A | B |
| apps/api/agentops_api (health, feedback, live runs with quota, auth, problem details, request spans) | A | A | B | A | B |
| apps/web (replay-first Next.js static demo, Playwright e2e) | B | A | B | A | A |
| fixtures/replays + agentops_evals.replays (recorded sanitized runs) | A | A | A | A | n/a |
| .harness/arch-rules.json arch-107 + LICENSE, SECURITY.md, docs/publishing.md (publication readiness) | B | n/a | A | A | n/a |

Ratings are judgments, not measurements: coverage is not measured yet (quality gates disabled), and performance has no baseline.

## Summary

- **Overall Quality Grade:** B (Phase 1 complete)
- **Blockers:** none
- **Areas requiring attention:** coverage not measured; uvicorn access logs are not JSON; `./init.sh` unusable until the harness supports uv (D-004); LiteLLM's Gemini/Groq paths download a tokenizer on first live call (D-005).
- **feat-012 passing:** hosted calls and live evaluation are tested with stubs and one
  owner-run free-tier Gemini 3.5 Flash-Lite run (corpus 11/50, benchmark 5/42; mostly
  abstentions, not a quality score). LLM adapter and API:
  test coverage B, type safety B/A respectively, documentation B, architecture A, performance B.
  Evaluation: coverage B, type safety A, documentation B, architecture A, performance B.
  Ratings are judgments; no live quality or provider-billing measurement is claimed.
- **feat-014 passing:** planning receives the tenant's quarters and the sales tool defaults
  to the two most recent; corpus evals-v1.1.0 tasks name their period. Live run: 2
  abstentions (was 36), 30 of 42 workflows reach report writing, 5 complete; report calls
  mostly fail on provider 503s and network outages. Workflow and tools: test coverage B,
  type safety A, documentation B, architecture A, performance B.
- **feat-015 passing:** at most two budget-reserved retries for 503/connection failures,
  1,024-token default output, OUTPUT_TRUNCATED. Live run: 22 of 42 workflows complete (was 5),
  27 retries; corpus 11/50 because expectations follow mock trajectories. LLM adapter: test
  coverage B, type safety A, documentation B, architecture A, performance B.
- **feat-030 passing:** the single workflow adds a document search with the task text after the
  plan's own calls whenever the plan has an authorized call and the tool-call budget has room,
  even if the plan already searches (D-023). The run detail and the corpus and benchmark results
  list each authorized search's call id and query; spans do not. The plan and the added search
  are authorized in one span. Offline and integration tests; in review, nine mutations of the
  behavior were all caught; mock corpus 50/50 with no case changing its result. Demo replays
  re-recorded. Not measured live.
  Agents workflow and evaluation: test coverage A, type safety A, documentation B, architecture A,
  performance B.
- **feat-029 passing:** corpus workflow results and benchmark runs record each tool call with
  its last policy decision and the evidence ids selected for the report; benchmark runs also
  keep the live failure reasons and the live REPORT.md lists the failed runs. Read from the run
  detail, so workflow, prompts and scoring are unchanged. Offline and integration tests with a
  stubbed provider; live run 8 used the fields to explain both of its failing cases.
  Evaluation: test coverage A, type safety A, documentation B, architecture A, performance B.
- **feat-028 passing:** in the single workflow, an authorized plan with at least one call but
  no document search gets one search with the task text (`platform-document-search`), through
  the same allowlist and gateway, when the tool-call budget allows; specialists and prompts
  unchanged (D-022; feat-030 later removed the condition that the plan has no search). Offline
  and integration tests; mock corpus 50/50. Live run 8 (d771f67): the
  added search ran in 22 single-workflow runs; corpus 40/41, benchmark 39/41 single, 41/41
  specialists.
  Agents workflow: test coverage A, type safety A, documentation B, architecture A,
  performance A.
- **feat-027 passing:** after the principal check, a task naming only YYYY-Qn quarters without
  sales data abstains with NO_SALES_DATA, before any model call, in both orchestrations;
  prompts unchanged. Offline and integration tests; mock corpus 50/50. Live runs 7 and 8:
  missing-01 and missing-02 abstained with no model call in every run.
  Agents workflow: test coverage A, type safety A, documentation B, architecture A,
  performance A.
- **feat-026 passing:** the citation policy reads an id wrapped in one pair of square brackets
  as the id inside and stores it bare; other forms and ids outside the context are still
  rejected; prompts unchanged. Offline and integration tests. Live runs 7 and 8: no citation
  was rejected. Policy: test coverage A, type safety A, documentation B, architecture A, performance A.
- **feat-025 passing:** an UNSUPPORTED_CITATION decision lists the citations missing from the
  report's context; benchmark runs and corpus results copy them as rejected_citations, and the
  evaluation CLI's --case reruns named cases. Offline and integration tests. A five-case live
  rerun used both and showed the bracketed ids that feat-026 accepts.
  Policy and evaluation: test coverage B, type safety A, documentation B, architecture A,
  performance B.
- **feat-024 passing:** with a checkpointer, run_task refuses a run id whose thread already has
  checkpoints (resume_task stays the only way to continue a run, D-021); the replay recorder
  clears its fixed replay threads first; all replays re-recorded on current code; the replay
  page shows sources not available to the user. Six-layer gate including replay UI e2e; no
  live run. Agents workflow, agentops_evals.replays and apps/web: test coverage A, type safety
  A, documentation B, architecture A, performance B (web A).
- **feat-022 passing:** no keys, tokens, private keys, cloud identifiers, personal addresses or
  tracked .env in any commit; arch-107 rejects user-profile and local project paths in tracked
  files; MIT license naming the owner, SECURITY.md private reporting route, docs/publishing.md
  with the owner-only settings; history not rewritten (D-020). Offline acceptance tests and
  check-arch only. Publication files and arch-107: test coverage B (the scan is pattern-based),
  documentation A, architecture A.
- **feat-023 passing:** gateway permission denials are recorded as evidence gaps and passed to
  the report step; access-01 accepts abstention or a completion with the gap recorded
  (evals-v1.3.0). Live run 6 (2f25200): corpus 41/41 live outcomes, access-01 completed with
  the gap recorded; benchmark 40/41 single, 37/41 specialists. Workflow and evaluation: test
  coverage B, type safety A, documentation B, architecture A, performance B.
- **feat-021 passing:** per-day quota 429s fail as QUOTA_EXHAUSTED and live corpus/benchmark
  runs stop early with not-run cases recorded. Offline tests only; no live run needed.
  Evaluation: test coverage B, type safety A, documentation B, architecture A, performance B.
- **feat-019 passing:** paced live calls and bounded, budget-reserved 429 retries. Live corpus
  37/41 (was 29/41) with no rate-limit failures; benchmark 37/41 single, 38/41 specialists.
  LLM adapter: test coverage B, type safety A, documentation B, architecture A, performance B.
- **feat-017 passing:** live expectations per workflow case (evals-v1.2.0, D-018) and error
  codes per result. Live corpus 29/41 with every failure a rate limit; benchmark 21/41 single,
  19/41 specialists. Evaluation: test coverage B, type safety A, documentation B,
  architecture A, performance B.

## Notes

- 2026-11-26: feat-020 introduces a benchmark-only fixed BM25 comparison using the
  existing permission-filtered typed reads and shared relevance metrics. Production
  ranking, source documents, frozen queries/judgments and historical reports stay
  unchanged. Comparison, benchmark metrics/CLI and new acceptance module ratings:
  coverage B, type safety A, documentation B, architecture A, performance B
  (judgments, not measured coverage/latency). No hosted calls or quality claims.
  At committed implementation `2268b1d`, paired v1 Recall@3/MRR stays 1.0/1.0;
  stress BM25 is 0.8264/0.7986 versus hashing 0.7639/0.7361, with zero forbidden
  hits. Individual recall and rank regressions are retained in the report.
  Production adoption is deferred pending independent held-out evidence.
  Final four-layer gate PASS at committed `a465fa1`, including all eight focused
  cases (four offline, four isolated integration). Full checks pass 167 offline
  tests, 136 isolated integration, nine UI e2e, strict mypy over 117 sources and
  14 architecture rules. Bound state/trail recorded; optional framework e2e stub,
  multi-repo and disabled quality are SKIP. Sprint: correctness B, completeness A,
  cleanliness A, continuity B (existing D-004 init limitation), overall B.
- 2026-11-26: feat-018 adds conditional policy-citation guidance in the shared
  report node and includes its template in prompt provenance. Module ratings:
  workflow coverage B for the new prompt behavior, type safety A, documentation B,
  architecture A and performance B; new acceptance tests B/A/B/A/B. Captured requests
  cover context inclusion/truncation, unchanged no-document prompts and rejection
  of citations missing from context. Both orchestrations use real permission-filtered
  retrieval with scripted providers. Hosted compliance/quality and entailment are
  not measured; existing benchmark reports and other replay artifacts are historical
  and unchanged. The deterministic sample replay's mock prompt-token count is refreshed
  from 308 to 366 through its existing recording test; all other fields are identical.
  Full check: 153 offline tests, nine UI e2e, strict mypy over 114 sources and
  14 architecture rules; isolated integration: 132 passed.
  Four-layer feat-018 gate PASS at committed bab2cce, including all nine focused
  acceptance cases; bound state/trail recorded. Sprint correctness B (test typing
  and coupled replay count fixes), completeness A, cleanliness A, continuity B
  (documented harness startup limitation), overall B. Optional unconfigured
  framework e2e, multi-repo and disabled quality are SKIP, not verification.
- 2026-11-26: feat-016 renewed its four-layer gate at 084e0c6 on main 7028f09,
  preserving completed hosted feat-015 and architecture docs. Combined checks:
  137 offline tests, 130 isolated integration tests, nine UI e2e, 14 architecture
  rules and strict mypy over 112 source files. Frozen corpus/reports and runtime
  retrieval code remain unchanged. Ratings remain B/A/B/A/B; sprint correctness B,
  completeness A, cleanliness A, continuity B (parallel bookkeeping), overall B.
  Optional unconfigured framework checks report SKIP, not verification.
- 2026-11-24: Renamed feat-016 passed a fresh four-layer gate at 90a0164 after
  reconciling published main. Full checks pass: 128 offline tests, 130 isolated
  integration tests, nine UI e2e, 14 architecture rules and strict mypy over 111
  sources. Retrieval test contents and frozen corpus/reports are unchanged; only
  identity/path and shared documentation are reconciled. Hosted feat-015
  declaration/state and feat-014 implementation/evidence are preserved exactly.
  Module ratings remain B/A/B/A/B. Optional unconfigured framework checks are SKIP.
- 2026-11-24: Retrieval stress (originally feat-015, renamed feat-016 with owner
  approval at landing) passed its original four-layer gate at cb5aafb. Adds a separately
  versioned synthetic stress corpus, paired reports/comparison and actual
  CLI acceptance, reusing unchanged retrieval code. Coverage B: both dataset selections,
  reproducibility, access-negative metrics and partially inaccessible multi-chunk
  judgments are exercised; no coverage percentage or real-world quality is claimed.
  Type safety A uses strict mypy; documentation B describes manual judgment intent,
  paired reproduction and limitations. Fourteen focused benchmark tests, 124 offline
  tests and nine UI e2e pass; mypy checks 110 source files. Corpus/code d6f0c3b:
  stress Recall@3 0.7639, MRR 0.7361 versus v1 1.0/1.0; four complete misses and four
  partial retrievals, both runs zero forbidden hits. No ranking/source/v1 changes.
  Optional unconfigured framework layers are SKIP. Sprint: correctness B (two
  natural-language judgment fixes before measurement), completeness A, cleanliness A,
  continuity B (documented init/parallel-landing constraints), overall B.
- 2026-11-19: harness adopted (D-001).
- 2026-11-24: feat-013 passed verify-feature at commit bae0993 in its independent lane,
  then passed a fresh combined-tree gate at ab39535 after integrating completed feat-012.
  Changed benchmark.py and the retrieval CLI, added datasets/retrieval/v1,
  testsuite/acceptance/feat_013 and benchmarks/retrieval/v1. Adds a synthetic retrieval
  benchmark without changing ranking. Coverage B: metric denominators, rank cutoffs,
  inaccessible judgments, CLI configuration and real tenant/role retrieval are exercised;
  no coverage percentage or held-out relevance quality is claimed. Type safety A:
  strict mypy. Documentation B: reproducible commands, provenance and limits are explicit.
  Twelve acceptance tests, 94 offline tests, 120 integration tests and nine UI e2e pass.
  Measured Recall@3=1.0 and MRR=1.0 across 12 answerable queries, with four unscored
  access queries and no forbidden hits. These synthetic vocabulary-overlap scores do
  not change the B coverage/performance judgments. Optional quality/multi-repo gates
  remain SKIP, not verified. Sprint rubric: correctness B (minor CLI/typing fixes),
  completeness A, cleanliness A, continuity B (documented init/worktree and landing
  constraints); overall B.
  Combined verification: 124 offline tests, 123 integration tests and nine UI e2e
  passed; strict mypy checks 109 source files. Existing feat-012 product code, live
  reports and gate evidence are unchanged. Landing only reconciles docs/bookkeeping,
  including one invalid rule annotation in the other session's note.
- 2026-11-19: feat-001 (M0.1) passed verify-feature at commit bd1f4e7. Added `apps/api/agentops_api` (Settings with mock default and live opt-in validator, JSON log formatter, health router, `create_app` factory) and `testsuite/` (network guard, settings env isolation, 16 tests). Type safety A: mypy strict clean over app and tests. Test coverage B: every declared behavior has an acceptance test; no coverage number yet. Documentation B: README, STANDARDS and D-003/D-004 updated; no API reference beyond FastAPI's generated OpenAPI.
- 2026-11-19: feat-003 (M1.1) passed verify-feature at commit b770f9d. Added `packages/core/agentops_core/llm` (typed contracts, error codes, deny-by-default capability registry, `LLMGateway`) and `packages/llm/agentops_llm` (scripted mock, LiteLLM adapter, provider selection, LiteLLM test stub); 36 feat-003 tests, 52 in the suite. Core: coverage A (every contract path exercised by the shared suite against two adapters; mutation spot-check of the capability check and live opt-in both caught), type safety A (mypy strict, no `Any`). LLM adapters: type safety B (the LiteLLM adapter handles SDK objects as `Any`), coverage B (no live provider exercised; error mapping verified with real LiteLLM exception classes).
- 2026-11-19: feat-002 (M0.2) passed verify-feature at commit bc63625 (all five layers, including the integration suite against Postgres). Added `packages/data/agentops_data` (SQL migrations with checksum drift detection, deterministic seed, typed tenant-scoped reads with role-based document access, migrate/seed CLI), `docker-compose.yml`, `infra/postgres/init/`, `datasets/synthetic/`, and the database readiness check in `apps/api/agentops_api/health.py`. Data package: coverage A (31 acceptance tests; tests were run failing before the implementation; mutation spot-checks of row-level security, the read-only grant and the role filter were each caught), type safety A (mypy strict). Infra: no automated check of the init script beyond the tests that depend on it.
- 2026-11-19: feat-004 (M1.2) passed verify-feature at commit 3918fa8 (all five layers). Added `packages/agents/agentops_agents` (7-node LangGraph workflow, typed read tools, tool and citation policy, limits as terminal states, RunDetail, run CLI) and `packages/retrieval/agentops_retrieval` (hashing embedder, chunk indexing via migration 0002, permission-filtered search, index CLI), plus `fixtures/llm/` and the recorded replay in `fixtures/replays/`. Agents: coverage A (17 feat-004 tests run failing before implementation; every terminal path tested; mutation spot-checks of citation enforcement, the LLM budget and the retrieval access filter each caught), type safety A (mypy strict; one documented `cast` at LangGraph's untyped stream output). Retrieval: coverage B (lexical embedder only; no semantic retrieval quality measured). Performance B for both: synchronous psycopg runs in worker threads.
- 2026-11-19: feat-005 (M2.1) passed verify-feature at commit 92c0ea6 (all five layers). Added `packages/tools/agentops_tools` (read tools moved from the workflow, `ToolGateway` with permission checks, approval binding and the policy log, MCP server and stdio entry point), migration 0003 and the `agentops_app` login. Tools: coverage A (31 feat-005 tests run failing before implementation; mutation spot-checks of the hash comparison, write-path expiry, write-path principal and permission checks each caught, after correcting two mis-targeted mutants), type safety A (mypy strict). Performance B: one database connection per gateway call.
- 2026-11-19: feat-006 (M2.2) passed verify-feature at commit 404b264 (all five layers). Added the `tool_executions` registry (migration 0004), `agentops_tools.tickets` (external-style, idempotent sandbox ticket service), `ToolGateway.recover_executions`, Postgres checkpoints (`agentops_agents.checkpoints`), the approval pause and `resume_task` in `agentops_agents.workflow`, and `agentops_core.aio`. Tools and agents: coverage A (11 feat-006 tests run failing before implementation, including 8-way concurrent retries and injected crash/ambiguous faults; mutation spot-checks of the reference lookup, the recovery lease and the approval interrupt each caught), type safety A (mypy strict). Documentation B: D-010 states the at-most-once scope; the checkpoint privacy limit is recorded but not fixed.
- 2026-11-19: feat-007 (M3.1) passed verify-feature at commit 5242686 (all five layers). Added `packages/telemetry/agentops_telemetry`, `packages/evals/agentops_evals`, `datasets/evals/v1` (50 cases, builder `build_v1.py`), the feedback endpoint and problem-details middleware in `apps/api/agentops_api`, migration 0005 and `agentops_data.feedback`; the workflow now reads through the gateway. Coverage A: tests run failing before implementation (the viewer case exposed a real access gap); eleven mutated eval expectations each failed with a precise reason; mutation spot-checks of the redaction wrapper, role permission, bearer comparison and principal decision each caught. Performance B: the 50-case corpus takes about 15 s locally, one database connection per gateway call. Documentation B: the corpus scores enforcement with scripted model turns, not model quality (D-011).
- 2026-11-19: feat-008 (M4.1) passed verify-feature at commit faacefa (code at 3adeb9f, results at faacefa). Added the specialist orchestration (Research and Data Analyst subgraphs, `aggregate_evidence`) to `agentops_agents.workflow`, `agentops_evals.benchmark` and `benchmarks/orchestration/v1/`. Coverage A: tests run failing first; mutation spot-checks of the decision rule (ties adopt), role tool restriction and the specialists' abstention check each caught; benchmark measured fields identical across two runs. Documentation A: D-012 and REPORT.md state sample size, mode, limits and the single tool-call difference. Arch compliance B: feat-008's declared layers do not start Postgres although its tests need it (declaration from session 001).
- 2026-11-19: feat-009 (M5.1) passed verify-feature at commit a8b8caf (all five layers; six screenshots kept as gate evidence and reviewed). Added `apps/web` (static export, catalog and replay pages, Playwright tests that fail on any non-local request), `fixtures/replays` (five recordings) and the recorder, `POST /v1/runs` with demo-token auth and a daily cap (migration 0006, `agentops_data.quota`), the shared `agentops_api.auth`, and reviewer docs (threat model, deployment checklist, operations runbook, known limitations). Web coverage B: e2e covers every page and the key interactions; there are no component unit tests. Performance A: the demo is static files. Arch compliance B: feat-009's Layer 3 also assumes PostgreSQL is running (its live-run tests).
- 2026-11-19: feat-010 (tenant-isolated checkpoints) passed verify-feature at commit 8f7ffc3 (all five layers). Changed `agentops_agents.checkpoints` (row-level security on the checkpoint tables, tenant-scoped saver connections) and `agentops_agents.workflow` (tenant-carrying thread ids, `resume_task(tenant_id=...)`). Coverage A: 5 tests run failing first (a forged cross-tenant checkpoint write was accepted before the change); mutation spot-checks of the RLS policies and of thread-id tenant validation each caught. Its declared layers start PostgreSQL themselves. Also this session: CI actions moved to Node 24 versions pinned by commit SHA (da138c1).
- 2026-11-19: feat-011 (HTTP approvals and resume) passed verify-feature at commit 9f7ae40 (all five layers). Changed `apps/api/agentops_api/runs.py` (propose_followup, GET run, approval decision plus resume, tenant-scoped checkpointer for every API run) and added `agentops_agents.workflow.load_run`. Coverage A: 10 tests run failing first; the 409 mapping mutant was caught; a mutant hard-wiring the checkpointer's tenant survived because the authenticated thread id alone keeps tenants apart (row-level security is the second layer, tested in feat-010), recorded in D-015.

---

_Update this document at session close: name each feature that passed (for example `feat-002`) under Notes and rate the modules it touched. `npm run clean-check` fails until every gate-verified feature is mentioned._
