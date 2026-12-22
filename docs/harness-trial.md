# Harness trial: which pieces earn their place

The harness gained most of its commands after this project's main work was done, so nobody knows which ones help. This trial finds out over the next five features. The criteria below were written before the first one.

**Question:** which harness pieces prevent an error or change a decision, and which only produce a record?

**What it cannot answer:** whether the full harness beats a minimal one (that needs the same tasks run both ways), or anything statistical. Five features in one project are a basis for a decision, not proof.

## Scope

- **Features:** the next five activated after this file reaches `main`, in order. They take slots F1 to F5. feat-028 is excluded: it passed its gate before the trial.
- **No new harness features** and no change to the harness during the trial, except a fix for something that blocks work.
- **Not on trial:** `check`, `activate` and `verify-feature`. They stay whatever the result.

## Pieces and what counts as an occasion

| Piece | Occasion |
|---|---|
| `shape` | A person brought an idea no feature declared |
| `clarify` | A feature was activated |
| `review` | A feature went to the gate |
| `evidence-check` | A pull request with a newly passing feature was opened (CI here does not run it: run it by hand) |
| Skills (`npm run skill` or native) | A skill was loaded |
| `pr` and `next` | A pull request was opened, or a new session was started from the printed prompt |
| Session note and handoff | A later session started and read them |
| "Mistakes caught" | A session note was written |
| Quality document | A feature passed the gate |
| README freshness check | A feature passed the gate |
| Lanes | Two features were worked on at the same time |
| Git hooks | A commit was made in a clone with the hooks installed |
| On demand: `run-plan`, `context-cost`, `skill-usage`, `report`, `sweep`, `backup-restore` | Someone needed what the command gives. Do not run one just to fill in the log |

## Codes

One code per piece and feature. When two fit, use the first in this list.

| Code | Meaning |
|---|---|
| `C` caught | It revealed a defect, and code, a test or a declaration changed because of it |
| `D` decided | It changed a decision before code was written |
| `N` noise | It raised a false alarm, or cost rework that improved nothing in the product |
| `R` record | It only produced a record |
| `-` | No occasion |

Rules for coding:

- **Credit goes to the first piece that revealed the problem.** A defect `npm run check` or the gate would have failed on anyway is not a `C`.
- **`C`, `D` and `N` need a line under Evidence** naming the commit, finding or file. Without one, the code is `R`.
- A problem inside the harness's own files or records is `N`, not `C`.
- For the session note and handoff, `C` or `D` needs a fact the later session used and could not have read from the code or git history.
- `R` is a normal result, not a failure. Do not look for a reason to avoid it.

## Verdicts, fixed in advance

After F5, count the codes of each piece and take the first row that applies:

| Result | Verdict |
|---|---|
| A `C` for a severe defect: wrong data, a security hole, data loss or a false `passing` | **Keep** |
| Fewer than 3 occasions | **Undecided**: the trial says nothing, and that is not a reason to remove it |
| At least as many `N` as `C` and `D` together, and at least one `N` | **Remove**, or fix and try again |
| `C` or `D` in 2 features or more | **Keep** |
| `C` or `D` in 1 feature | **Optional**: off by default |
| Only `R` | **Remove**, or merge it into another record |

The agent fills in the log and the evidence. **A person sets the verdicts**, because the agent that used a piece is a poor judge of it. If a rule has to change midway, add a dated line under Amendments; codes already given stay.

## Log

Fill in the feature's column in its post-gate bookkeeping commit. The session note and handoff cell is filled in by the next session that reads them. `Gate minutes` comes from the gate's own layer times. Fill in `Bookkeeping commits` by counting the feature's commits that touch only harness records.

| Piece | F1 | F2 | F3 | F4 | F5 | Verdict |
|---|---|---|---|---|---|---|
| Feature id | feat-029 | feat-030 | | | | |
| `shape` | D | R | | | | |
| `clarify` | R | D | | | | |
| `review` | C | C | | | | |
| `evidence-check` | N | R | | | | |
| Skills | R | R | | | | |
| `pr` and `next` | R | R | | | | |
| Session note and handoff | R | | | | | |
| "Mistakes caught" | R | R | | | | |
| Quality document | R | R | | | | |
| README freshness check | R | R | | | | |
| Lanes | - | - | | | | |
| Git hooks | - | - | | | | |
| On demand (name it) | - | - | | | | |
| Gate minutes | 4.2 | 5.0 | | | | |
| Bookkeeping commits | 3 | 3 | | | | |

## Evidence

One line per `C`, `D` or `N`: slot, piece, code, what happened, and the commit, finding or file.

- F1 `shape` `D`: answering its questions from the code, before anything was declared, changed what to build: corpus results already had the failure reasons, and the evidence in context was added because tool calls no longer explain a missing citation after feat-028 (feat-029's behavior in `feature_list.json`, 8653f6b, against the next step in `progress/039-2026-12-03.md`). The command's own output did not show this; reading the files it lists did.
- F1 `review` `C`: live tool call ids can carry Gemini's thought signature, which would have filled the results and `REPORT.md` with opaque text. Every check had passed (finding 1 in `.harness/reviews/feat-029.md`, fixed in e50ce98 with a test).
- F1 `evidence-check` `N`: it failed because this file changed after the evidence commit e50ce98. No code had changed. The cause is the trial itself, which asks for this column after the gate: the files the check accepts then (`BOOKKEEPING_PATHS` and `POST_GATE_PATHS` in `scripts/framework-check.mjs`) do not include it, so every slot will repeat the alarm.
- F2 `clarify` `D`: the approved behavior of feat-030 did not mention that feat-028's declaration and tests say the opposite ("a plan that already searches is unchanged"). The recorded clarification put that to the owner, who approved correcting them in the code commit before any code was written (`.harness/state/feat-030.json`, abd3ff5; done in e497b5c). `shape` ran in the same session and its note does not say which of the two raised the question first; the code follows the file that holds it.
- F2 `review` `C`: the plan was authorized twice, so every ordinary single-workflow run emitted two `policy.evaluate` spans and counts taken from traces doubled. Every check had passed (finding 2 in `.harness/reviews/feat-030.md`, fixed in 4746a59 with a test).

## Amendments

- 2026-12-15, before F2: run `evidence-check` on the post-gate bookkeeping commit, **before** this file is edited, and code that result. Then fill in the feature's column in a commit of its own. This replaces "Fill in the feature's column in its post-gate bookkeeping commit" under Log.
  - Why: the trial asks for an edit to this file after the gate, and `evidence-check` accepts only harness records then, so it fails on every feature whatever the state of the code.
  - A later failure that names only `docs/harness-trial.md` is caused by the trial. It gets no code. A failure that names any other file is coded as usual.
  - F1's `N` stays, because codes already given stay. It came from this ordering, not from the command: at a2b75d8 this file is the only one the failure names, and with the same records committed without this file the command passes. The person who sets the verdict decides what weight to give it.
