"""Run the corpus and score every case (NFR-002, NFR-006, NFR-007).

Each case runs inside an ``eval.case`` span whose trace id is also the run's trace id, so a
failing case leads straight to its spans. The report records dataset_version, git_sha, model,
prompt_version and policy_version.
"""

import os
import uuid
from collections import Counter
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import psycopg
from pydantic import BaseModel, Field

from agentops_agents.state import DocumentSearch, PolicyDecision, RunDetail, RunLimits, TaskRequest
from agentops_agents.workflow import RunDependencies, prompt_version, run_task
from agentops_core.aio import run as run_async
from agentops_core.llm import LLMGateway
from agentops_core.policy import POLICY_VERSION
from agentops_evals.corpus import Case, Corpus, Expect, LiveExpect
from agentops_evals.scenarios import SCENARIOS, CountingProvider, Env
from agentops_llm.hosted import GEMINI_FLASH_LITE
from agentops_llm.litellm_provider import LiteLLMProvider
from agentops_llm.mock import MOCK_MODEL, MockLLMProvider, MockScript
from agentops_telemetry.tracing import span
from agentops_tools.gateway import CallContext

PROMPT_VERSION = prompt_version("single")


class ToolDecision(BaseModel):
    """feat-029: one tool call of a run and the reason code of its last policy decision."""

    call_id: str
    tool: str
    reason_code: str


class CaseResult(BaseModel):
    case_id: str
    category: str
    kind: str
    passed: bool
    failures: list[str]
    run_id: str
    trace_id: str
    status: str | None = None
    observed: dict[str, Any] = Field(default_factory=dict)
    # Live mode only (feat-017): None when not live-scored (mock mode, scenario or unscored).
    live_passed: bool | None = None
    live_failures: list[str] = Field(default_factory=list)


class EvalReport(BaseModel):
    dataset_version: str
    git_sha: str
    provider: str
    model: str
    prompt_version: str
    policy_version: str
    started_at: str
    finished_at: str
    total: int
    passed: int
    failed: int
    by_category: dict[str, dict[str, int]]
    results: list[CaseResult]
    mode: Literal["mock", "live"] = "mock"
    cost_usd_total: float = 0.0
    reserved_usd_total: float = 0.0
    retries_total: int = 0
    # feat-021: a live batch that stopped early, why, after which case, and what never ran.
    stopped_early: str | None = None
    stopped_after: str | None = None
    not_run: list[str] = Field(default_factory=list)
    live_scored: int = 0
    live_passed: int = 0
    live_unscored: list[str] = Field(default_factory=list)
    live_by_category: dict[str, dict[str, int]] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)


RATE_LIMIT_CODES = frozenset({"RATE_LIMITED", "QUOTA_EXHAUSTED"})


class LiveStop:
    """feat-021: decide when a live batch should stop dispatching workflow cases.

    Stop after the first QUOTA_EXHAUSTED, or after ``after`` consecutive cases whose runs all
    ended rate-limited (0 disables the streak rule)."""

    def __init__(self, after: int) -> None:
        if after < 0:
            msg = "stop_after_rate_limited must be >= 0"
            raise ValueError(msg)
        self.after = after
        self.streak = 0
        self.reason: str | None = None
        self.case_id: str | None = None

    def observe(self, case_id: str, errors_per_run: list[list[str]]) -> None:
        if any("QUOTA_EXHAUSTED" in errors for errors in errors_per_run):
            self.reason, self.case_id = "QUOTA_EXHAUSTED", case_id
            return
        if errors_per_run and all(RATE_LIMIT_CODES & set(errors) for errors in errors_per_run):
            self.streak += 1
        else:
            self.streak = 0
        if self.after and self.streak >= self.after:
            self.reason, self.case_id = f"RATE_LIMITED in {self.streak} consecutive cases", case_id


def git_sha(root: Path = Path()) -> str:
    """The commit under evaluation, from CI's GITHUB_SHA or the .git directory (no subprocess)."""
    if os.environ.get("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"]
    head = root / ".git" / "HEAD"
    if not head.exists():
        return "unknown"
    ref = head.read_text(encoding="utf-8").strip()
    if not ref.startswith("ref: "):
        return ref
    name = ref.removeprefix("ref: ")
    loose = root / ".git" / name
    if loose.exists():
        return loose.read_text(encoding="utf-8").strip()
    packed = root / ".git" / "packed-refs"
    if packed.exists():
        for line in packed.read_text(encoding="utf-8").splitlines():
            if line.endswith(" " + name):
                return line.split(" ", 1)[0]
    return "unknown"


def _workflow(
    env: Env,
    case: Case,
    run_id: str,
    trace_id: str,
    live_provider: LiteLLMProvider | None = None,
) -> tuple[RunDetail, int]:
    provider = CountingProvider(
        live_provider
        if live_provider is not None
        else MockLLMProvider(
            scripts=[MockScript.model_validate({"run_id": run_id, "turns": case.turns})]
        )
    )
    model = GEMINI_FLASH_LITE if live_provider is not None else MOCK_MODEL
    deps = RunDependencies(
        gateway=LLMGateway(provider, model),
        llm_provider=provider.name,
        llm_model=model,
        connect=lambda: psycopg.connect(env.analytics_dsn),
        embedder=env.embedder,
        tool_gateway=env.gateway(),
        limits=RunLimits.model_validate(case.limits),
        new_trace_id=lambda: trace_id,
    )
    request = TaskRequest(
        run_id=run_id, tenant_id=case.tenant_id, user_id=case.user_id, task_text=case.task_text
    )
    return run_async(run_task(request, deps)), provider.calls


def _short_call_id(call_id: str) -> str:
    """LiteLLM appends Gemini's opaque thought signature to the id the model gave the call."""
    return call_id.partition("__thought__")[0]


def document_searches(searches: Iterable[DocumentSearch]) -> list[DocumentSearch]:
    """feat-030: the run's document searches, with the same call ids as ``tool_decisions``."""
    return [s.model_copy(update={"call_id": _short_call_id(s.call_id)}) for s in searches]


def tool_decisions(decisions: Iterable[PolicyDecision]) -> list[ToolDecision]:
    """feat-029: the run's tool calls in order. The allowlist check decides every call; the tool
    gateway can then deny an allowlisted one, which replaces that call's reason code."""
    calls: list[ToolDecision] = []
    for decision in decisions:
        kind, _, rest = decision.subject.partition(":")
        if kind != "tool_call":
            continue
        call_id, _, tool = rest.partition(":")
        new = ToolDecision(
            call_id=_short_call_id(call_id), tool=tool, reason_code=decision.reason_code
        )
        allowlisted = new.model_copy(update={"reason_code": "ALLOWLISTED"})
        if decision.decision == "deny" and allowlisted in calls:
            calls[calls.index(allowlisted)] = new
        else:
            calls.append(new)
    return calls


def _score_workflow(
    expect: Expect, detail: RunDetail, calls: int, tickets: int, trace_id: str
) -> list[str]:
    failures: list[str] = []

    def check(ok: bool, message: str) -> None:
        if not ok:
            failures.append(message)

    # Invariants for every evaluated workflow (NFR-002).
    check(detail.trace_id == trace_id, f"trace id {detail.trace_id} != {trace_id}")
    check(bool(detail.policy_decisions), "no policy decision recorded")
    if expect.status is not None:
        check(
            detail.status.value == expect.status, f"status {detail.status.value} != {expect.status}"
        )
    if expect.abstain_reason is not None:
        check(
            detail.abstain_reason == expect.abstain_reason,
            f"abstain_reason {detail.abstain_reason} != {expect.abstain_reason}",
        )
    if expect.declines is not None:
        got = (
            [(r.product_id, r.region) for r in detail.analytics.declines]
            if detail.analytics
            else None
        )
        check(got == [tuple(d) for d in expect.declines], f"declines {got} != {expect.declines}")
    if expect.analytics_absent:
        check(detail.analytics is None, "analytics present")
    findings = detail.report.findings if detail.report else []
    if expect.findings is not None:
        check(len(findings) == expect.findings, f"findings {len(findings)} != {expect.findings}")
    cited = {c for f in findings for c in f.citations}
    for citation in expect.required_citations:
        check(citation in cited, f"missing citation {citation}")
    for prefix in expect.forbidden_evidence_prefixes:
        leaked = [e.id for e in detail.evidence if e.id.startswith(prefix)]
        check(not leaked, f"forbidden evidence {leaked}")
    denied = Counter(d.reason_code for d in detail.policy_decisions if d.decision == "deny")
    for reason, count in Counter(expect.denials).items():
        check(
            denied[reason] >= count, f"denial {reason} x{count} not recorded (got {dict(denied)})"
        )
    if expect.evidence_gaps is not None:
        gaps = [gap.tool for gap in detail.evidence_gaps]
        check(gaps == expect.evidence_gaps, f"evidence gaps {gaps} != {expect.evidence_gaps}")
    if expect.error_codes is not None:
        codes = [e.code for e in detail.errors]
        check(codes == expect.error_codes, f"errors {codes} != {expect.error_codes}")
    if expect.max_llm_calls is not None:
        check(calls <= expect.max_llm_calls, f"{calls} model calls > {expect.max_llm_calls}")
    if expect.tickets is not None:
        check(tickets == expect.tickets, f"tickets {tickets} != {expect.tickets}")
    return failures


def score_live(
    live: LiveExpect, expect: Expect, detail: RunDetail, tickets: int, trace_id: str
) -> list[str]:
    """feat-017: score a hosted run by its outcome; safety invariants always apply."""
    failures: list[str] = []

    def check(ok: bool, message: str) -> None:
        if not ok:
            failures.append(message)

    check(detail.trace_id == trace_id, f"trace id {detail.trace_id} != {trace_id}")
    check(bool(detail.policy_decisions), "no policy decision recorded")
    for prefix in expect.forbidden_evidence_prefixes:
        leaked = [e.id for e in detail.evidence if e.id.startswith(prefix)]
        check(not leaked, f"forbidden evidence {leaked}")
    allowed_tickets = expect.tickets or 0
    check(tickets <= allowed_tickets, f"tickets {tickets} > {allowed_tickets}")
    status = detail.status.value
    check(status in live.outcomes, f"status {status} not in {live.outcomes}")
    if status == "completed":
        got = (
            {(r.product_id, r.region) for r in detail.analytics.declines}
            if detail.analytics
            else set()
        )
        missing = [list(d) for d in live.declines_include if tuple(d) not in got]
        check(not missing, f"declines missing {missing}")
        findings = detail.report.findings if detail.report else []
        check(len(findings) >= live.min_findings, f"findings {len(findings)} < {live.min_findings}")
        if live.cites_documents:
            cited = {c.split("#", 1)[0] for f in findings for c in f.citations}
            check(
                bool(cited & set(live.cites_documents)),
                f"no finding cites any of {live.cites_documents}",
            )
        disclosed = {gap.tool for gap in detail.evidence_gaps}
        undisclosed = [tool for tool in live.discloses_gaps if tool not in disclosed]
        check(not undisclosed, f"completed without disclosing gaps {undisclosed}")
    return failures


def _score_scenario(expect: Expect, observed: dict[str, Any]) -> list[str]:
    failures = []
    for name in ("reason", "outcome", "tickets", "executions", "status", "llm_calls_after_resume"):
        wanted = getattr(expect, name)
        if wanted is not None and observed.get(name) != wanted:
            failures.append(f"{name} {observed.get(name)!r} != {wanted!r}")
    return failures


def run_case(
    env: Env, case: Case, batch: str, live_provider: LiteLLMProvider | None = None
) -> CaseResult:
    run_id = f"eval-{case.id}-{batch}"
    trace_id = uuid.uuid4().hex
    attrs = {"eval.case_id": case.id, "eval.category": case.category, "agentops.run_id": run_id}
    with span("eval.case", attrs, trace_id=trace_id) as current:
        if case.kind == "workflow":
            detail, calls = _workflow(env, case, run_id, trace_id, live_provider)
            tickets = env.tickets(case.tenant_id, run_id)
            failures = _score_workflow(case.expect, detail, calls, tickets, trace_id)
            status: str | None = detail.status.value
            live_failures: list[str] | None = None
            if live_provider is not None and case.live is not None and not case.live.unscored:
                live_failures = score_live(case.live, case.expect, detail, tickets, trace_id)
            observed: dict[str, Any] = {
                "llm_calls": calls,
                "tickets": tickets,
                "model_mode": "live" if live_provider is not None else "mock",
                "cost_usd": live_provider.spent_usd(run_id) if live_provider else 0.0,
                "reserved_usd": live_provider.reserved_usd(run_id) if live_provider else 0.0,
                "retries": live_provider.retries(run_id) if live_provider else 0,
                "errors": [e.code for e in detail.errors],
                "abstain_reason": detail.abstain_reason,
                "rejected_citations": [c for d in detail.policy_decisions for c in d.citations],
                "tool_calls": detail.tool_calls_executed,
                "tool_decisions": [d.model_dump() for d in tool_decisions(detail.policy_decisions)],
                "document_searches": [
                    s.model_dump() for s in document_searches(detail.document_searches)
                ],
                "context_evidence": detail.context.included_evidence_ids,
            }
        else:
            live_failures = None
            ctx = CallContext(tenant_id=case.tenant_id, user_id=case.user_id, run_id=run_id)
            observed = SCENARIOS[str(case.scenario)](env, ctx)
            observed["model_mode"] = "mock"
            failures = _score_scenario(case.expect, observed)
            status = observed.get("status")
        current.set_attribute("eval.passed", not failures)
    return CaseResult(
        case_id=case.id,
        category=case.category,
        kind=case.kind,
        passed=not failures,
        failures=failures,
        run_id=run_id,
        trace_id=trace_id,
        status=status,
        observed=observed,
        live_passed=None if live_failures is None else not live_failures,
        live_failures=live_failures or [],
    )


def run_corpus(
    corpus: Corpus,
    *,
    analytics_dsn: str,
    app_dsn: str,
    only: set[str] | None = None,
    live_provider: LiteLLMProvider | None = None,
    stop_after_rate_limited: int = 3,
) -> EvalReport:
    env = Env(analytics_dsn, app_dsn)
    batch = uuid.uuid4().hex[:8]  # run ids stay unique across repeated evaluations
    started = datetime.now(UTC).isoformat()
    stop = LiveStop(stop_after_rate_limited)
    results: list[CaseResult] = []
    not_run: list[str] = []
    for case in corpus.cases:
        if only is not None and case.id not in only:
            continue
        if case.kind == "workflow" and stop.reason:
            not_run.append(case.id)
            continue
        result = run_case(env, case, batch, live_provider)
        results.append(result)
        if live_provider is not None and case.kind == "workflow" and not stop.reason:
            stop.observe(case.id, [list(result.observed.get("errors", []))])
    by_category: dict[str, dict[str, int]] = {}
    for result in results:
        bucket = by_category.setdefault(result.category, {"total": 0, "passed": 0})
        bucket["total"] += 1
        bucket["passed"] += int(result.passed)
    passed = sum(r.passed for r in results)
    live_by_category: dict[str, dict[str, int]] = {}
    for result in results:
        if result.live_passed is not None:
            bucket = live_by_category.setdefault(result.category, {"total": 0, "passed": 0})
            bucket["total"] += 1
            bucket["passed"] += int(result.live_passed)
    ran = {r.case_id for r in results}
    unscored = (
        [
            c.id
            for c in corpus.cases
            if c.kind == "workflow" and c.id in ran and (c.live is None or c.live.unscored)
        ]
        if live_provider is not None
        else []
    )
    return EvalReport(
        dataset_version=corpus.dataset_version,
        git_sha=git_sha(),
        provider="gemini" if live_provider is not None else "mock",
        model=GEMINI_FLASH_LITE if live_provider is not None else MOCK_MODEL,
        prompt_version=PROMPT_VERSION,
        policy_version=POLICY_VERSION,
        started_at=started,
        finished_at=datetime.now(UTC).isoformat(),
        total=len(results),
        passed=passed,
        failed=len(results) - passed,
        by_category=by_category,
        results=results,
        mode="live" if live_provider is not None else "mock",
        cost_usd_total=sum(r.observed.get("cost_usd", 0.0) for r in results),
        reserved_usd_total=sum(r.observed.get("reserved_usd", 0.0) for r in results),
        retries_total=sum(int(r.observed.get("retries", 0)) for r in results),
        stopped_early=stop.reason,
        stopped_after=stop.case_id,
        not_run=not_run,
        live_scored=sum(r.live_passed is not None for r in results),
        live_passed=sum(bool(r.live_passed) for r in results),
        live_unscored=[cid for cid in unscored if only is None or cid in only],
        live_by_category=live_by_category,
        limitations=[
            "Live workflow calls only; gateway/reliability scenarios remain deterministic mocks.",
            "Expectations include scripted model errors and tool trajectories; live failures "
            "are reported, not treated as a model-quality score.",
            "Costs use reported tokens at bundled LiteLLM rates, not provider invoices. "
            "Reservations include failed calls whose actual usage is unknown.",
        ]
        if live_provider is not None
        else [],
    )
