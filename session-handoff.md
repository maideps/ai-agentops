# Session Handoff

## Current Objective

- Goal: land feat-030 (branch feat-030-task-text-search from main b6d1da0): the single workflow always searches documents with the task text, and results record every document query.
- Current status: feat-001 through feat-029 passing on main (feat-029 merged as d771f67, #17; live run 8 as 471db2d, #18; documentation refresh as b6d1da0, #19). feat-030 passes its gate on the branch and waits for the owner's merge; no active feature. The repository is public, with private vulnerability reporting on.
- Branch: feat-030-task-text-search. feat-029-live-failure-reasons, live-run-8 and docs-refresh-after-run-8 are merged and not deleted (local and origin). Landing on main needs owner approval. Merge feature PRs with a merge commit, not a squash: a squash leaves verify-feature evidence naming commits outside main and fails clean-check.

## Completed

- Session 044: feat-030 gate PASS (five layers at 4746a59). The added search now runs after the plan's own calls even when the plan searches; RunDetail.document_searches and the evaluation results list each query. feat-028's declaration and tests corrected as approved; replays re-recorded. The mock corpus is 50/50 with no case changing its result.
- Session 043: #19 merged. feat-030 declared with the owner's approval; D-023 recorded.
- Session 042: #18 merged. known-limitations.md, quality-document.md and architecture-map.html corrected through feat-029 and live run 8; no code change.
- Session 041: live run 8 at d771f67: corpus 40/41 live outcomes; benchmark single 39/41, specialists 41/41. feat-028's search ran in 22 runs. multi-04 failed twice because the model's own query missed the returns policy; inject-03 timed out once.
- Session 040: feat-029 gate PASS (five layers at e50ce98). Corpus workflow results and benchmark runs record tool_decisions and context_evidence; benchmark runs keep live_failures and the live REPORT.md lists failed runs. No workflow, prompt or scoring change.
- 2026-12-15: feat-028 (#14), the harness upgrade (#15) and the harness trial (#16) merged.
- Session 039: feat-028 gate PASS (five layers at 8ef1756). Run 7's single-workflow multi-07 run made one tool call and cited no policy; authorize_tools now adds a document search (platform-document-search, task text as query) when an authorized plan has none and the budget allows (D-022).
- 2026-12-03: #11 (b3f9b3c) and #12 (2713e93) merged with merge commits, CI passing on both; #11's failed push run was an Ubuntu mirror timeout and passed on rerun. All eleven merged branches and the two sibling worktrees deleted.
- Session 038: live run 7 at 9447786: corpus 38/41 live outcomes; benchmark single 40/41, specialists 41/41; no rejected citations, missing-01/02 abstained before planning in every run.
- Session 037: note for the GitHub Pages replay demo (#5, deploys succeeding through 9447786); twelve merged local branches deleted.
- Session 036: feat-027 gate PASS (five layers at c31f977): a task naming only YYYY-Qn quarters without data abstains with NO_SALES_DATA before planning; missing-data replay re-recorded.
- Session 035: five-case live rerun (specialists 5/5, single 3/5) showed the model copying brackets around evidence ids; feat-026 gate PASS (five layers at 5013444): the citation policy accepts one surrounding pair of brackets.
- Session 034: feat-025 gate PASS (five layers at 12ad172). UNSUPPORTED_CITATION decisions list the missing citations; reports copy them as rejected_citations; --case reruns named cases; replays re-recorded.
- Session 033: live run 6 on main 2f25200: corpus 41/41 live outcomes (was 37/41), access-01 completed with the gap recorded; benchmark 40/41 single, 37/41 specialists (keep_single_workflow). No early stop.
- feat-020 and feat-021 landed on main (bd5d55e), both gates passing on the merged tree.
- feat-023 landed on main (c2235fa).
- Session 032: README restructured (results, usage, complete roadmap, map link); architecture map updated through feat-024.
- feat-024 landed (6b607df, session 031): run ids single-use with a checkpointer; recorder clears its replay threads; all replays re-recorded; replay page shows evidence gaps (D-021).
- feat-022 landed (a5d579c) and the repository was made public (session 030): no secrets in any commit; personal details removed from two notes; owner-named MIT license; SECURITY.md; docs/publishing.md; arch-107 rejects local machine paths (D-020).
- feat-023 (session 029): gateway PERMISSION_DENIED decisions become evidence gaps in the run detail and the report prompt; access-01 accepts abstention or a completion with the gap recorded (evals-v1.3.0, D-019).

## Verification

| Check | Result | Evidence |
|---|---|---|
| feat-030 gate | PASS, five layers at 4746a59 | .harness/state/feat-030.json and trail |
| feat-029 gate | PASS, five layers at e50ce98 | .harness/state/feat-029.json and trail |
| feat-028 gate | PASS, five layers at 8ef1756 | .harness/state/feat-028.json and trail |
| feat-024 gate | PASS, six layers incl. replay UI e2e | .harness/state/feat-024.json and trail |
| feat-022 gate | PASS, four layers at 7dca999 | .harness/state/feat-022.json and trail |
| feat-023 gate | PASS, five layers at 0f51fe2 | .harness/state/feat-023.json and trail |
| Mock corpus evals-v1.3.0 | 50/50 (integration suite) | testsuite/acceptance/feat_007 |
| Live corpus v1.3.0 at d771f67 (run 8) | live outcomes 40/41; 12 retries | benchmarks/evals/v1.3/live-run8/evals-live.json |
| Live benchmark at d771f67 (run 8) | single 39/41, specialists 41/41 | benchmarks/orchestration/v1/live-run8/REPORT.md |
| Live corpus v1.3.0 at 9447786 (run 7) | live outcomes 38/41; 8 retries | benchmarks/evals/v1.3/live-run7/evals-live.json |
| Live benchmark at 9447786 (run 7) | single 40/41, specialists 41/41 | benchmarks/orchestration/v1/live-run7/REPORT.md |
| Live corpus v1.3.0 at 2f25200 (run 6) | live outcomes 41/41; 1 retry | benchmarks/evals/v1.3/live-merged-018-023/evals-live.json |
| Live benchmark at 2f25200 (run 6) | single 40/41, specialists 37/41 | benchmarks/orchestration/v1/live-merged-018-023/REPORT.md |
| Live corpus v1.2.0 at 92ac088 (feat-019) | live outcomes 37/41; no RATE_LIMITED | benchmarks/evals/v1.2/live-feat019/evals-live.json |

## Decisions

- D-023: the single workflow always adds a document search with the task text (feat-030).
- D-022: the single workflow adds a document search its plan skipped, through the same allowlist and gateway.
- D-021: run ids are single-use; resume_task is the only way to continue a run.
- D-020: publish without rewriting history; visibility and account settings stay with the owner.
- D-019: evidence gaps come from the gateway, never the model, and only whole tools are listed.

## Risks

- Live cases run once per orchestration. Runs 5, 7 and 8 favour specialists by one, one and two cases (one of run 8's two is a provider timeout); run 6 favoured the single workflow because of bracketed evidence ids, fixed by feat-026.
- The single workflow's own document query missed the returns policy in 6 of 12 runs with the same task text (specialists: 0 of 7). feat-030 adds a search with the task text and records the queries, but no live run has measured it. Run 8 did not record its queries, so why they missed is unknown.
- The committed mock benchmark report predates several features, by the owner's decision: its tool-call and token figures no longer match the current code (session 044's note has the new ones).
- Provider timeouts are not retried (possible double billing); runs 7 and 8 lost one case each.
- Every seeded role may read documents; a viewer lacks sales. Session 039's note says the opposite.
- The owner's .env had a second, empty GEMINI_API_KEY line that blanks the key when loaded line by line.
- The scorer checks the recorded gap, not whether the summary's wording mentions it.
- Each replay recording changes the approved-ticket replay's approval id, ticket id and expiry.
- Live runs need the owner's `.env` (unreadable to the assistant); run them from the owner's terminal with fresh cap approval.
- Parallel agents allocate feature and session numbers independently; fetch origin/main before declaring the next feature.
- The architecture map is hand-maintained (now through feat-030); GitHub shows its source, so readers open it locally. ./init.sh remains unusable (D-004).

## Next Step

- The owner merges the feat-030 pull request with a merge commit once CI passes (CI also runs the web e2e tests, which cannot run on the owner's machine).
- After the merge, live run 9 measures feat-030. It spends quota, so it needs separate approval of its caps.
- The next session that reads this handoff fills in F2's "Session note and handoff" cell of docs/harness-trial.md.
