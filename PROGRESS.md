# Progress Log

Generated current-state dashboard and index of the per-session notes in `progress/`.

After adding or updating a session note, regenerate this file with `node scripts/framework-check.mjs progress-update`.

<!-- BEGIN GENERATED PROGRESS -->
## Current Verified State

- Project root: this repository
- Primary startup command: `./init.sh`
- Primary verification command: `make check` (make-free equivalent: `npm run check`)
- Active feature: none
- Passing features (30): feat-001 — M0.1 Environment and application skeleton, feat-002 — M0.2 Synthetic data and persistence, feat-003 — M1.1 Model provider port and mock, feat-004 — M1.2 First vertical-slice graph, feat-005 — M2.1 MCP server and policy gateway, feat-006 — M2.2 Idempotency and fault recovery, feat-007 — M3.1 Observability, security evaluation and feedback, feat-008 — M4.1 Three-specialist comparison, feat-009 — M5.1 Demo and portfolio evidence, feat-010 — Phase 2: tenant-isolated run checkpoints, feat-011 — Phase 2: HTTP approvals and run resume, feat-012 — Phase 2: hosted-model live run, feat-013 — Phase 2: retrieval relevance baseline, feat-014 — Phase 2: hosted planning knows the available sales quarters, feat-015 — Phase 2: hosted-call reliability, feat-016 — Phase 2: retrieval stress corpus and baseline comparison, feat-017 — Phase 2: live evaluation scores answers, not mock trajectories, feat-018 — Phase 2: policy-aware report citation guidance, feat-019 — Phase 2: live calls stay within provider rate limits, feat-020 — Phase 2: offline BM25 retrieval comparison, feat-021 — Phase 2: live evaluation stops when the provider quota runs out, feat-022 — Phase 2: the repository is ready to be public, feat-023 — Phase 2: runs record the sources the user's role kept from them, feat-024 — Phase 2: demo replays are current and repeatable, feat-025 — Phase 2: rejected citations are recorded and live cases can be rerun one by one, feat-026 — Phase 2: bracketed citations of context evidence are accepted, feat-027 — Phase 2: a task naming only quarters without data abstains before planning, feat-028 — Phase 2: the single workflow searches documents when its plan skips them, feat-029 — Phase 2: live results record why a case fails and what its run did, feat-030 — Phase 2: the single workflow always searches documents with the task text
- Failing/blocked features: none
- Planned features (0): none
- Last evidence: feat-030 — Phase 2: the single workflow always searches documents with the task text — All verification layers passed via node scripts/framework-check.mjs verify-feature (2026-12-22T20:05:35.479Z)

## Session Index

- [Session 001 — 2026-11-19 — Adopt the AI Harness Framework (M0.0)](progress/001-2026-11-19.md)
- [Session 002 — 2026-11-19 — feat-001 M0.1 keyless FastAPI skeleton](progress/002-2026-11-19.md)
- [Session 003 — 2026-11-19 — feat-003 M1.1 LLM provider port and mock](progress/003-2026-11-19.md)
- [Session 004 — 2026-11-19 — feat-002 M0.2 synthetic data and Postgres isolation](progress/004-2026-11-19.md)
- [Session 005 — 2026-11-19 — feat-004 M1.2 first vertical-slice workflow](progress/005-2026-11-19.md)
- [Session 006 — 2026-11-19 — feat-005 M2.1 tool gateway, approvals and MCP server](progress/006-2026-11-19.md)
- [Session 007 — 2026-11-19 — History rewrite: blueprint PDF removed, single author](progress/007-2026-11-19.md)
- [Session 008 — 2026-11-19 — feat-006 M2.2 execution registry, recovery and resumable runs](progress/008-2026-11-19.md)
- [Session 009 — 2026-11-19 — feat-007 M3.1 tracing, feedback and evaluation corpus](progress/009-2026-11-19.md)
- [Session 010 — 2026-11-19 — feat-008 M4.1 specialists vs single-workflow benchmark](progress/010-2026-11-19.md)
- [Session 011 — 2026-11-19 — feat-009 M5.1 replay demo, live runs and reviewer docs](progress/011-2026-11-19.md)
- [Session 012 — 2026-11-19 — feat-010 tenant-isolated checkpoints; CI on Node 24](progress/012-2026-11-19.md)
- [Session 013 — 2026-11-19 — feat-011 HTTP approvals and run resume](progress/013-2026-11-19.md)
- [Session 014 — 2026-11-24 — Declare feat-012 hosted-model live run (Gemini Flash-Lite)](progress/014-2026-11-24.md)
- [Session 015 — 2026-11-24 — feat-012 offline hosted-model checkpoint](progress/015-2026-11-24.md)
- [Session 016 — 2026-11-24 — feat-012 live Gemini evidence and gate](progress/016-2026-11-24.md)
- [Session 017 — 2026-11-24 — feat-013 independent retrieval benchmark](progress/017-2026-11-24.md)
- [Session 018 — 2026-11-24 — Land feat-013 alongside completed hosted-model support](progress/018-2026-11-24.md)
- [Session 019 — 2026-11-24 — feat-014 planning knows the available sales quarters](progress/019-2026-11-24.md)
- [Session 020 — 2026-11-24 — feat-015 hosted-call reliability](progress/020-2026-11-24.md)
- [Session 021 — 2026-11-24 — Retrieval stress corpus, now feat-016](progress/021-2026-11-24.md)
- [Session 022 — 2026-11-24 — Reconcile retrieval stress as feat-016 before the pause](progress/022-2026-11-24.md)
- [Session 023 — 2026-11-26 — Resume feat-016 landing on completed hosted reliability](progress/023-2026-11-26.md)
- [Session 024 — 2026-11-26 — feat-017 live evaluation scores answers](progress/024-2026-11-26.md)
- [Session 025 — 2026-11-26 — feat-018 policy-aware report citation guidance](progress/025-2026-11-26.md)
- [Session 026 — 2026-11-26 — feat-019 live calls stay within provider rate limits](progress/026-2026-11-26.md)
- [Session 027 — 2026-11-26 — feat-020 offline BM25 retrieval comparison](progress/027-2026-11-26.md)
- [Session 028 — 2026-11-26 — feat-021 live evaluation stops when the provider quota runs out](progress/028-2026-11-26.md)
- [Session 029 — 2026-11-26 — feat-023 runs record the sources the user's role kept from them](progress/029-2026-11-26.md)
- [Session 030 — 2026-11-26 — feat-022 the repository is ready to be public](progress/030-2026-11-26.md)
- [Session 031 — 2026-11-26 — feat-024 demo replays are current and repeatable](progress/031-2026-11-26.md)
- [Session 032 — 2026-11-26 — README and architecture map rewritten for public readers](progress/032-2026-11-26.md)
- [Session 033 — 2026-11-30 — Live run 6 measures feat-018, feat-021 and feat-023](progress/033-2026-11-30.md)
- [Session 034 — 2026-11-30 — feat-025 rejected citations are recorded and live cases can be rerun one by one](progress/034-2026-11-30.md)
- [Session 035 — 2026-11-30 — feat-026 bracketed citations of context evidence are accepted](progress/035-2026-11-30.md)
- [Session 036 — 2026-12-01 — feat-027 a task naming only quarters without data abstains before planning](progress/036-2026-12-01.md)
- [Session 037 — 2026-12-01 — Record of the GitHub Pages replay demo (#5) and branch cleanup](progress/037-2026-12-01.md)
- [Session 038 — 2026-12-01 — Live run 7 measures feat-026 and feat-027](progress/038-2026-12-01.md)
- [Session 039 — 2026-12-03 — feat-028: the single workflow searches documents when its plan skips them](progress/039-2026-12-03.md)
- [Session 040 — 2026-12-15 — feat-029: live results record why a case fails and what its run did](progress/040-2026-12-15.md)
- [Session 041 — 2026-12-15 — Live run 8 measures feat-028 and explains its failures with feat-029](progress/041-2026-12-15.md)
- [Session 042 — 2026-12-22 — Land live run 8 and bring the limitations, quality document and architecture map up to date](progress/042-2026-12-22.md)
- [Session 043 — 2026-12-22 — Declare feat-030: the single workflow always searches documents with the task text](progress/043-2026-12-22.md)
- [Session 044 — 2026-12-22 — feat-030: the single workflow always searches documents with the task text](progress/044-2026-12-22.md)
<!-- END GENERATED PROGRESS -->
