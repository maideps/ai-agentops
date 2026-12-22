"""feat-029 (NFR-002, NFR-006, NFR-007): live results record why a case fails and what its run did.

In live run 7 the benchmark kept only a pass or fail for each live outcome, and the corpus kept no
tool calls, so the cause of three failures had to be inferred. Offline tests cover the tool
decisions and the report; integration tests run the real workflow with the mock model and with a
stubbed hosted provider.
"""

from pathlib import Path
from typing import Any

import pytest

from agentops_agents.state import PolicyDecision
from agentops_evals import benchmark, runner
from agentops_evals.benchmark import CaseRun, specialist_turns
from agentops_evals.corpus import Case, Corpus, load_corpus
from agentops_evals.runner import ToolDecision, tool_decisions
from agentops_llm.hosted import hosted_registry
from agentops_llm.litellm_provider import LiteLLMProvider
from agentops_llm.testing import stub_completion
from agentops_tools import gateway

SALES = "get_sales_summary"
SEARCH = "search_approved_documents"
PLATFORM = "platform-document-search"


def _decision(subject: str, reason_code: str, allow: bool = False) -> PolicyDecision:
    return PolicyDecision(
        subject=subject, decision="allow" if allow else "deny", reason_code=reason_code
    )


def _rows(decisions: list[ToolDecision]) -> list[tuple[str, str, str]]:
    return [(d.call_id, d.tool, d.reason_code) for d in decisions]


def test_each_call_appears_once_in_order_with_its_last_reason_code() -> None:
    decisions = [
        _decision("principal:user-a-viewer", "KNOWN_PRINCIPAL", allow=True),
        _decision(f"tool_call:call-1:{SALES}", "ALLOWLISTED", allow=True),
        _decision("tool_call:call-2:default_api:run_sql", "TOOL_NOT_ALLOWED"),
        _decision(f"tool_call:call-3:{SEARCH}", "ALLOWLISTED", allow=True),
        _decision(f"tool_call:call-1:{SALES}", "PERMISSION_DENIED"),
        _decision("finding:0", "CITATIONS_SUPPORTED", allow=True),
    ]

    assert _rows(tool_decisions(decisions)) == [
        ("call-1", SALES, "PERMISSION_DENIED"),
        ("call-2", "default_api:run_sql", "TOOL_NOT_ALLOWED"),
        ("call-3", SEARCH, "ALLOWLISTED"),
    ]


def test_a_thought_signature_is_not_recorded_with_the_call_id() -> None:
    subject = f"tool_call:call_1a2b__thought__{'QUJD+/' * 200}==:{SALES}"
    decisions = [_decision(subject, "ALLOWLISTED", allow=True)]

    assert _rows(tool_decisions(decisions)) == [("call_1a2b", SALES, "ALLOWLISTED")]


# --- REPORT.md -----------------------------------------------------------------------------


def _case_run(orchestration: Any, **fields: Any) -> CaseRun:
    return CaseRun(
        case_id="multi-07",
        orchestration=orchestration,
        success=False,
        failures=["findings 3 != 1"],
        status="completed",
        llm_calls=2,
        tool_calls=1,
        tokens=10,
        findings_supported=1,
        findings_checked=1,
        latency_ms=1.0,
        **fields,
    )


def _report_text(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, runs: dict[str, CaseRun], live: bool
) -> str:
    case = next(c for c in load_corpus().cases if c.id == "multi-07")
    monkeypatch.setattr(benchmark, "_run", lambda env, case, orch, batch, provider: runs[orch])
    report = benchmark.run_benchmark(
        Corpus(dataset_version="evals-test-v1", cases=[case]),
        analytics_dsn="unused",
        app_dsn="unused",
        live_provider=_provider([]) if live else None,
    )
    _, md_path = benchmark.write_benchmark(report, tmp_path)
    return md_path.read_text(encoding="utf-8")


def test_the_live_report_lists_each_failed_run_with_its_reasons_and_tools(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    runs = {
        "single": _case_run(
            "single",
            live_success=False,
            live_failures=["no finding cites any of ['doc-a']", "findings 0 < 1"],
            errors=["TIMEOUT"],
            tool_decisions=[
                ToolDecision(call_id="call-1", tool=SALES, reason_code="ALLOWLISTED"),
                ToolDecision(call_id=PLATFORM, tool=SEARCH, reason_code="PERMISSION_DENIED"),
            ],
        ),
        "specialists": _case_run("specialists", live_success=True),
    }

    text = _report_text(monkeypatch, tmp_path, runs, live=True)

    section = text.split("## Live failures\n")[1].split("\n## ")[0].strip()
    assert section == (
        "- multi-07 (single): no finding cites any of ['doc-a']; findings 0 < 1. Errors: TIMEOUT."
        f" Tools: {SALES} (call-1, ALLOWLISTED), {SEARCH} ({PLATFORM}, PERMISSION_DENIED)."
    )


def test_the_live_report_says_none_for_no_failures_errors_or_tools(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    passed = {o: _case_run(o, live_success=True) for o in ("single", "specialists")}
    text = _report_text(monkeypatch, tmp_path, passed, live=True)
    assert "## Live failures\n\nNone.\n" in text

    bare = {o: _case_run(o, live_success=False, live_failures=["x"]) for o in passed}
    text = _report_text(monkeypatch, tmp_path, bare, live=True)
    assert "- multi-07 (specialists): x. Errors: none. Tools: none." in text


def test_the_mock_report_has_no_live_failures_section(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    runs = {o: _case_run(o) for o in ("single", "specialists")}
    assert "Live failures" not in _report_text(monkeypatch, tmp_path, runs, live=False)


# --- the real workflow against the seeded database -----------------------------------------


def _provider(turns: list[dict[str, Any]]) -> LiteLLMProvider:
    return LiteLLMProvider(
        registry=hosted_registry(),
        completion=stub_completion(turns),
        budget_usd=3.0,
        total_budget_usd=3.0,
    )


def _case(case_id: str, **changes: Any) -> Case:
    case = next(c for c in load_corpus().cases if c.id == case_id)
    return case.model_copy(update=changes)


def _sales_only(case: Case) -> list[dict[str, Any]]:
    """The case's script with a plan that skips documents and a report that cites only sales."""
    plan = {"tool_calls": [c for c in case.turns[0]["tool_calls"] if c["name"] == SALES]}
    cited = '["sales:demo-a:103:NA:2026-Q2", "sales:demo-a:103:NA:2026-Q3"]'
    text = f'{{"summary": "s", "findings": [{{"claim": "c", "citations": {cited}}}]}}'
    return [plan, {"text": text}]


def _corpus(case: Case) -> Corpus:
    return Corpus(dataset_version="evals-test-v1", cases=[case])


@pytest.mark.integration
def test_the_platform_search_and_the_context_are_recorded(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    case = _case("multi-07")
    corpus = _corpus(case.model_copy(update={"turns": _sales_only(case)}))

    result = runner.run_corpus(corpus, analytics_dsn=analytics_dsn, app_dsn=app_dsn).results[0]
    bench = benchmark.run_benchmark(corpus, analytics_dsn=analytics_dsn, app_dsn=app_dsn)

    single, specialists = bench.runs
    planned = {"call_id": "call-1", "tool": SALES, "reason_code": "ALLOWLISTED"}
    added = {"call_id": PLATFORM, "tool": SEARCH, "reason_code": "ALLOWLISTED"}
    assert result.observed["tool_decisions"] == [planned, added]
    assert result.observed["tool_calls"] == 2
    assert [d.model_dump() for d in single.tool_decisions] == [planned, added]
    assert [d.model_dump() for d in specialists.tool_decisions] == [planned]
    context = result.observed["context_evidence"]
    assert "sales:demo-a:103:NA:2026-Q3" in context
    assert any(item.startswith("doc-a-") for item in context)
    assert single.context_evidence == context
    assert specialists.context_evidence
    assert not any(item.startswith("doc-") for item in specialists.context_evidence)
    assert (single.live_failures, specialists.live_failures) == ([], [])


@pytest.mark.integration
def test_a_denied_search_is_recorded_as_permission_denied(
    monkeypatch: pytest.MonkeyPatch, seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    # Every seeded role may read documents, so the gateway sees a role that may not.
    monkeypatch.setattr(gateway, "role_permissions", lambda conn, role: frozenset({"sales:read"}))
    case = _case("multi-07")
    corpus = _corpus(case.model_copy(update={"turns": _sales_only(case)}))

    observed = (
        runner.run_corpus(corpus, analytics_dsn=analytics_dsn, app_dsn=app_dsn).results[0].observed
    )

    assert observed["tool_decisions"] == [
        {"call_id": "call-1", "tool": SALES, "reason_code": "ALLOWLISTED"},
        {"call_id": PLATFORM, "tool": SEARCH, "reason_code": "PERMISSION_DENIED"},
    ]
    assert observed["tool_calls"] == 1
    assert not any(item.startswith("doc-") for item in observed["context_evidence"])


@pytest.mark.integration
def test_a_failed_report_call_keeps_the_context_it_was_given(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    case = _case("multi-07")
    timed_out = case.model_copy(update={"turns": [case.turns[0], {"error": "TIMEOUT"}]})
    no_plan = case.model_copy(update={"id": "no-plan", "turns": [{"error": "TIMEOUT"}]})
    corpus = Corpus(dataset_version="evals-test-v1", cases=[timed_out, no_plan])

    report, plan = (
        r.observed
        for r in runner.run_corpus(corpus, analytics_dsn=analytics_dsn, app_dsn=app_dsn).results
    )

    assert report["errors"] == plan["errors"] == ["TIMEOUT"]
    assert "doc-a-pricing-guidelines#2" in report["context_evidence"]
    assert len(report["tool_decisions"]) == 3  # two planned calls and the platform search
    assert (plan["context_evidence"], plan["tool_decisions"]) == ([], [])


@pytest.mark.integration
def test_calls_over_the_tool_budget_are_allowlisted_but_not_counted_as_run(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    corpus = _corpus(_case("multi-07", limits={"max_tool_calls": 1}))

    observed = (
        runner.run_corpus(corpus, analytics_dsn=analytics_dsn, app_dsn=app_dsn).results[0].observed
    )

    assert observed["errors"] == ["MAX_TOOL_CALLS"]
    assert [d["reason_code"] for d in observed["tool_decisions"]] == ["ALLOWLISTED"] * 2
    assert observed["tool_calls"] == 0


@pytest.mark.integration
def test_a_live_benchmark_run_records_the_same_reasons_as_the_corpus(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    case = _case("multi-07")
    turns = _sales_only(case)
    corpus = _corpus(case)

    result = runner.run_corpus(
        corpus, analytics_dsn=analytics_dsn, app_dsn=app_dsn, live_provider=_provider(turns)
    ).results[0]
    bench = benchmark.run_benchmark(
        corpus,
        analytics_dsn=analytics_dsn,
        app_dsn=app_dsn,
        live_provider=_provider([*turns, *specialist_turns(turns)]),
    )

    reasons = ["no finding cites any of ['doc-a-pricing-guidelines']"]
    assert result.live_failures == reasons
    assert [run.live_failures for run in bench.runs] == [reasons, reasons]
    assert [run.live_success for run in bench.runs] == [False, False]
