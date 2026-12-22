"""feat-030 (FR-012, NFR-002): the single workflow always searches documents with the task text.

In live run 8 the model searched documents with its own query and missed the returns policy in 6 of
12 single-workflow runs with the same task text. Offline tests cover when the search is added, its
query and the recorded queries; integration tests run the real workflow with the mock model against
the seeded database.
"""

import asyncio
import json
from pathlib import Path
from typing import Any, cast

import psycopg
import pytest

from agentops_agents import workflow
from agentops_agents.state import AgentRunState, DocumentSearch, RunDetail, RunLimits, TaskRequest
from agentops_agents.tools import READ_TOOLS
from agentops_agents.workflow import (
    DOCUMENT_SEARCH_FALLBACK_ID,
    Orchestration,
    RunDependencies,
    document_search_fallback,
    run_task,
)
from agentops_core.llm import LLMGateway, ToolCall
from agentops_evals import benchmark, runner
from agentops_evals.benchmark import specialist_turns
from agentops_evals.corpus import Case, Corpus, load_corpus
from agentops_evals.runner import document_searches
from agentops_llm.hosted import hosted_registry
from agentops_llm.litellm_provider import LiteLLMProvider
from agentops_llm.mock import MOCK_MODEL, approx_tokens
from agentops_llm.testing import stub_completion
from agentops_retrieval.embedding import HashingEmbedder
from agentops_tools import gateway
from agentops_tools.gateway import ToolGateway
from testsuite.acceptance.feat_014.test_quarter_context import RecordingProvider

SALES_TOOL = "get_sales_summary"
SEARCH_TOOL = "search_approved_documents"
PLATFORM = "platform-document-search"
TASK = (
    "Analyze quarterly sales from 2026-Q2 to 2026-Q3, identify the three largest declines, "
    "consult relevant company policies and prepare a cited executive summary."
)
# With k=3 this query finds the pricing guidelines and the press kit, not the returns policy.
MISSES_RETURNS = "camping stoves list price"
RETURNS_POLICY = "doc-a-returns-policy#1"
REPLAYS = Path("fixtures/replays")

SALES = ToolCall(id="call-1", name=SALES_TOOL, arguments={})
SEARCH = ToolCall(id="call-2", name=SEARCH_TOOL, arguments={"query": MISSES_RETURNS, "k": 3})


# --- offline: when the search is added, and its query --------------------------------------


@pytest.mark.parametrize(
    "authorized", [[SALES], [SEARCH], [SALES, SEARCH]], ids=["sales", "search", "both"]
)
def test_the_search_is_added_whether_or_not_the_plan_searches(authorized: list[ToolCall]) -> None:
    assert document_search_fallback(authorized, READ_TOOLS, TASK) == ToolCall(
        id=PLATFORM, name=SEARCH_TOOL, arguments={"query": TASK}
    )


def test_the_search_is_added_when_the_plan_already_uses_the_task_text() -> None:
    same = SEARCH.model_copy(update={"arguments": {"query": TASK}})
    assert document_search_fallback([same], READ_TOOLS, TASK) is not None


@pytest.mark.parametrize(
    ("authorized", "tools"),
    [([], READ_TOOLS), ([SALES], {SALES_TOOL: READ_TOOLS[SALES_TOOL]})],
    ids=["no-authorized-call", "search-not-offered"],
)
def test_no_search_without_an_authorized_call_or_the_tool(
    authorized: list[ToolCall], tools: Any
) -> None:
    assert document_search_fallback(authorized, tools, TASK) is None


def _no_database() -> psycopg.Connection:
    raise AssertionError("this test must not open a database")


def _authorize(plan: list[ToolCall], *, task: str = TASK, **limits: int) -> dict[str, Any]:
    deps = RunDependencies(
        gateway=LLMGateway(RecordingProvider("r", []), MOCK_MODEL),
        llm_provider="mock",
        llm_model=MOCK_MODEL,
        connect=_no_database,
        embedder=HashingEmbedder(),
        limits=RunLimits(**limits),
    )
    state = cast(
        AgentRunState,
        {
            "run_id": "r",
            "task_text": task,
            "proposed_tool_calls": [call.model_dump() for call in plan],
        },
    )
    return asyncio.run(workflow._Run(deps, None, 0.0).authorize_tools(state))


def test_the_added_search_goes_last_with_the_default_k_through_the_allowlist() -> None:
    update = _authorize([SEARCH, SALES], task="x" * 400)

    calls = update["authorized_tool_calls"]
    assert [call["id"] for call in calls] == ["call-2", "call-1", PLATFORM]
    assert calls[-1]["arguments"] == {"query": "x" * 300, "k": 4}
    assert [(d["subject"], d["reason_code"]) for d in update["policy_decisions"]] == [
        (f"tool_call:call-2:{SEARCH_TOOL}", "ALLOWLISTED"),
        (f"tool_call:call-1:{SALES_TOOL}", "ALLOWLISTED"),
        (f"tool_call:{PLATFORM}:{SEARCH_TOOL}", "ALLOWLISTED"),
    ]


def test_each_authorized_search_is_recorded_once_and_a_refused_one_is_not() -> None:
    refused = ToolCall(id="call-3", name=SEARCH_TOOL, arguments={"query": "x", "tenant_id": "b"})
    update = _authorize([SALES, SEARCH, refused])

    assert update["document_searches"] == [
        {"call_id": "call-2", "query": MISSES_RETURNS},
        {"call_id": PLATFORM, "query": TASK},
    ]


def test_without_room_in_the_budget_the_plan_runs_as_it_was() -> None:
    update = _authorize([SALES, SEARCH], max_tool_calls=2)

    assert "status" not in update and "errors" not in update
    assert [call["id"] for call in update["authorized_tool_calls"]] == ["call-1", "call-2"]
    assert update["document_searches"] == [{"call_id": "call-2", "query": MISSES_RETURNS}]


def test_a_plan_over_the_budget_still_ends_the_run() -> None:
    update = _authorize([SALES, SEARCH], max_tool_calls=1)

    assert [error["code"] for error in update["errors"]] == ["MAX_TOOL_CALLS"]
    assert PLATFORM not in [call["id"] for call in update["authorized_tool_calls"]]


def test_the_plan_and_the_added_search_are_authorized_in_one_span(span_exporter: Any) -> None:
    refused = ToolCall(id="call-3", name="run_sql", arguments={})
    span_exporter.clear()
    _authorize([SALES, SEARCH, refused])

    [policy] = [s for s in span_exporter.get_finished_spans() if s.name == "policy.evaluate"]
    assert policy.attributes["agentops.allowed"] == 3
    assert policy.attributes["agentops.denied"] == 1


# --- offline: the recorded queries ---------------------------------------------------------


def test_results_cut_the_thought_signature_from_the_call_id() -> None:
    searches = [
        DocumentSearch(call_id=f"call_1a2b__thought__{'QUJD+/' * 200}==", query="returns"),
        DocumentSearch(call_id=PLATFORM, query=TASK),
    ]

    assert [(s.call_id, s.query) for s in document_searches(searches)] == [
        ("call_1a2b", "returns"),
        (PLATFORM, TASK),
    ]


def test_a_run_recorded_before_this_feature_has_no_searches() -> None:
    raw = json.loads((REPLAYS / "run-sample-q3-declines.json").read_text(encoding="utf-8"))
    raw.pop("document_searches")
    assert RunDetail.model_validate(raw).document_searches == []


def test_the_committed_replays_list_their_searches() -> None:
    entries = json.loads((REPLAYS / "index.json").read_text(encoding="utf-8"))["replays"]
    for entry in entries:
        raw = json.loads((REPLAYS / entry["file"]).read_text(encoding="utf-8"))
        ids = [search["call_id"] for search in raw["document_searches"]]
        expected = [] if entry["id"] == "missing-data" else ["call-2", PLATFORM]
        assert ids == expected, entry["id"]


# --- integration: the real workflow against the seeded database ----------------------------


def _case(**changes: Any) -> Case:
    """multi-07: a sales call plus a document search whose query misses the returns policy."""
    case = next(c for c in load_corpus().cases if c.id == "multi-07")
    assert case.turns[0]["tool_calls"][1]["arguments"] == SEARCH.arguments
    assert case.task_text == TASK
    return case.model_copy(update=changes)


def _run(
    analytics_dsn: str,
    app_dsn: str,
    run_id: str,
    *,
    orchestration: Orchestration = "single",
    turns: list[dict[str, Any]] | None = None,
    task: str = TASK,
    **limits: int,
) -> tuple[RunDetail, RecordingProvider]:
    turns = turns or _case().turns
    if orchestration == "specialists":
        turns = specialist_turns(turns)
    provider = RecordingProvider(run_id, turns)
    deps = RunDependencies(
        gateway=LLMGateway(provider, MOCK_MODEL),
        llm_provider="mock",
        llm_model=MOCK_MODEL,
        connect=lambda: psycopg.connect(analytics_dsn),
        embedder=HashingEmbedder(),
        limits=RunLimits(**limits),
        tool_gateway=ToolGateway(
            connect=lambda: psycopg.connect(app_dsn), embedder=HashingEmbedder()
        ),
        orchestration=orchestration,
    )
    request = TaskRequest(
        run_id=run_id, tenant_id="demo-a", user_id="user-a-analyst", task_text=task
    )
    return asyncio.run(run_task(request, deps)), provider


def _searches(detail: RunDetail) -> list[tuple[str, str]]:
    return [(search.call_id, search.query) for search in detail.document_searches]


@pytest.mark.integration
def test_a_plan_whose_query_misses_the_returns_policy_still_gets_it(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    # The budget leaves no room for the added search, so this run has only the plan's own query.
    planned, _ = _run(analytics_dsn, app_dsn, "feat030-planned", max_tool_calls=2)
    detail, provider = _run(analytics_dsn, app_dsn, "feat030-added")

    assert not any("returns-policy" in item for item in planned.context.included_evidence_ids)
    assert planned.status == detail.status == "completed"
    assert planned.errors == []
    assert (planned.tool_calls_executed, detail.tool_calls_executed) == (2, 3)
    assert _searches(planned) == [("call-2", MISSES_RETURNS)]

    assert RETURNS_POLICY in detail.context.included_evidence_ids
    assert f"[{RETURNS_POLICY}]" in provider.requests[-1].messages[1].content
    assert _searches(detail) == [("call-2", MISSES_RETURNS), (PLATFORM, TASK)]
    assert detail.llm_calls == planned.llm_calls == len(provider.requests) == 2


@pytest.mark.integration
def test_a_passage_both_searches_find_appears_once(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    turns = _case().turns
    alone = {"tool_calls": [turns[0]["tool_calls"][0]]}
    task_only, _ = _run(analytics_dsn, app_dsn, "feat030-task", turns=[alone, turns[1]])
    planned, _ = _run(analytics_dsn, app_dsn, "feat030-plan", max_tool_calls=2)
    detail, _ = _run(analytics_dsn, app_dsn, "feat030-both")

    ids = [item.id for item in detail.evidence]
    found = [{i.id for i in run.evidence if i.kind == "document"} for run in (planned, task_only)]
    assert found[0] & found[1], "the two searches must overlap for this test to mean anything"
    assert len(ids) == len(set(ids))
    assert found[0] | found[1] <= set(ids)
    assert len(detail.context.included_evidence_ids) == len(ids)


@pytest.mark.integration
def test_a_full_context_drops_the_added_passages_first(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    planned, _ = _run(analytics_dsn, app_dsn, "feat030-fit", max_tool_calls=2)
    full = planned.context.estimated_tokens
    detail, _ = _run(analytics_dsn, app_dsn, "feat030-full", max_context_tokens=full)

    assert detail.context.included_evidence_ids == planned.context.included_evidence_ids
    added = [i.id for i in detail.evidence if i.id not in planned.context.included_evidence_ids]
    assert added and detail.context.dropped_evidence_ids == added
    assert full == sum(approx_tokens(f"[{i.id}] {i.text}") for i in planned.evidence)


@pytest.mark.integration
def test_a_role_that_may_not_read_documents_is_denied_both_searches(
    monkeypatch: pytest.MonkeyPatch, seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    # Every seeded role may read documents, so the gateway sees a role that may not.
    monkeypatch.setattr(gateway, "role_permissions", lambda conn, role: frozenset({"sales:read"}))
    detail, _ = _run(analytics_dsn, app_dsn, "feat030-denied")

    denied = [d.subject for d in detail.policy_decisions if d.reason_code == "PERMISSION_DENIED"]
    assert denied == [f"tool_call:call-2:{SEARCH_TOOL}", f"tool_call:{PLATFORM}:{SEARCH_TOOL}"]
    assert [(gap.tool, gap.source) for gap in detail.evidence_gaps] == [
        (SEARCH_TOOL, "company documents")
    ]
    assert not [item for item in detail.evidence if item.kind == "document"]
    assert _searches(detail) == [("call-2", MISSES_RETURNS), (PLATFORM, TASK)]


@pytest.mark.integration
def test_specialists_get_no_added_search_and_keep_the_queries_of_both_roles(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    sales, search = _case().turns[0]["tool_calls"]
    second = {"id": "call-3", "name": SEARCH_TOOL, "arguments": {"query": "press kit", "k": 1}}
    turns = [{"tool_calls": [sales, search, second]}, _case().turns[1]]
    detail, _ = _run(
        analytics_dsn, app_dsn, "feat030-spec", orchestration="specialists", turns=turns
    )

    # The analyst authorizes its sales call after the research role recorded its searches.
    assert _searches(detail) == [("call-2", MISSES_RETURNS), ("call-3", "press kit")]
    assert detail.tool_calls_executed == 3
    assert not any(PLATFORM in d.subject for d in detail.policy_decisions)


@pytest.mark.integration
@pytest.mark.parametrize("orchestration", benchmark.ORCHESTRATIONS)
def test_spans_carry_no_query_text(
    seeded_db: str,
    analytics_dsn: str,
    app_dsn: str,
    span_exporter: Any,
    orchestration: Orchestration,
) -> None:
    span_exporter.clear()
    detail, _ = _run(
        analytics_dsn, app_dsn, f"feat030-{orchestration}", orchestration=orchestration
    )

    exported = "\n".join(s.to_json() for s in span_exporter.get_finished_spans())
    assert "rag.retrieve" in exported
    assert detail.document_searches
    for search in detail.document_searches:
        assert search.query not in exported


@pytest.mark.integration
def test_corpus_and_benchmark_results_copy_the_queries(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    corpus = Corpus(dataset_version="evals-test-v1", cases=[_case()])

    result = runner.run_corpus(corpus, analytics_dsn=analytics_dsn, app_dsn=app_dsn).results[0]
    bench = benchmark.run_benchmark(corpus, analytics_dsn=analytics_dsn, app_dsn=app_dsn)

    planned = {"call_id": "call-2", "query": MISSES_RETURNS}
    added = {"call_id": PLATFORM, "query": TASK}
    single, specialists = bench.runs
    assert result.observed["document_searches"] == [planned, added]
    assert [s.model_dump() for s in single.document_searches] == [planned, added]
    assert [s.model_dump() for s in specialists.document_searches] == [planned]


@pytest.mark.integration
def test_live_results_record_the_short_call_id(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    turns = json.loads(json.dumps(_case().turns))
    turns[0]["tool_calls"][1]["id"] = f"call_1a2b__thought__{'QUJD+/' * 20}=="
    provider = LiteLLMProvider(
        registry=hosted_registry(),
        completion=stub_completion(turns),
        budget_usd=3.0,
        total_budget_usd=3.0,
    )
    corpus = Corpus(dataset_version="evals-test-v1", cases=[_case()])

    observed = (
        runner.run_corpus(
            corpus, analytics_dsn=analytics_dsn, app_dsn=app_dsn, live_provider=provider
        )
        .results[0]
        .observed
    )

    assert [s["call_id"] for s in observed["document_searches"]] == ["call_1a2b", PLATFORM]
    assert [d["call_id"] for d in observed["tool_decisions"]][1:] == ["call_1a2b", PLATFORM]


def test_the_platform_call_keeps_its_id() -> None:
    assert DOCUMENT_SEARCH_FALLBACK_ID == PLATFORM
