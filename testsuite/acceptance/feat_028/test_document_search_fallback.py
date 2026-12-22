"""feat-028 (FR-012): the single workflow searches documents when its plan skips them.

Every corpus task asks to consult company policies. In live run 7 the single-workflow multi-07
benchmark run made one tool call and its report cited no policy document, while every
multi-source run with two tool calls passed. Offline tests cover when the fallback call is made;
integration tests run the workflow with the mock model against the seeded database.
Since feat-030 a plan that already searches gets the added search too (D-023).
"""

import asyncio
import json
from typing import Any

import psycopg
import pytest

from agentops_agents.state import RunDetail, RunLimits, TaskRequest
from agentops_agents.tools import READ_TOOLS
from agentops_agents.workflow import (
    DOCUMENT_SEARCH_FALLBACK_ID,
    Orchestration,
    RunDependencies,
    document_search_fallback,
    run_task,
)
from agentops_core.llm import LLMGateway, ToolCall
from agentops_evals.benchmark import specialist_turns
from agentops_llm.mock import MOCK_MODEL
from agentops_retrieval.embedding import HashingEmbedder
from agentops_tools.gateway import ToolGateway
from testsuite.acceptance.feat_004.harness import LLM_FIXTURES
from testsuite.acceptance.feat_014.test_quarter_context import RecordingProvider

TASK = (
    "Analyze quarterly sales from 2026-Q2 to 2026-Q3, identify the three largest declines, "
    "consult relevant company policies and prepare a cited executive summary."
)
SALES = ToolCall(id="call-1", name="get_sales_summary", arguments={})
SEARCH = ToolCall(id="call-2", name="search_approved_documents", arguments={"query": "returns"})
FALLBACK_SUBJECT = f"tool_call:{DOCUMENT_SEARCH_FALLBACK_ID}:search_approved_documents"


def test_a_plan_without_a_document_search_gets_one_with_the_task_text() -> None:
    call = document_search_fallback([SALES], READ_TOOLS, TASK)

    assert call == ToolCall(
        id=DOCUMENT_SEARCH_FALLBACK_ID,
        name="search_approved_documents",
        arguments={"query": TASK},
    )


def test_the_fallback_query_is_cut_to_what_the_search_tool_accepts() -> None:
    call = document_search_fallback([SALES], READ_TOOLS, "x" * 400)

    assert call is not None and call.arguments == {"query": "x" * 300}
    READ_TOOLS["search_approved_documents"].args_model.model_validate(call.arguments)


@pytest.mark.parametrize(
    ("authorized", "tools"),
    [
        ([], READ_TOOLS),
        ([SALES], {"get_sales_summary": READ_TOOLS["get_sales_summary"]}),
    ],
    ids=["no-call", "search-not-offered"],
)
def test_no_fallback_without_a_call_or_without_the_tool(
    authorized: list[ToolCall], tools: Any
) -> None:
    assert document_search_fallback(authorized, tools, TASK) is None


@pytest.mark.parametrize("authorized", [[SALES, SEARCH], [SEARCH]], ids=["both", "only-search"])
def test_a_plan_that_already_searches_gets_the_fallback_too(authorized: list[ToolCall]) -> None:
    call = document_search_fallback(authorized, READ_TOOLS, TASK)

    assert call is not None and call.arguments == {"query": TASK}


def _sample_turns(plan: list[str]) -> list[dict[str, Any]]:
    sample = json.loads((LLM_FIXTURES / "run-sample-q3-declines.json").read_text(encoding="utf-8"))
    turns: list[dict[str, Any]] = sample["turns"]
    first = {**turns[0], "tool_calls": [c for c in turns[0]["tool_calls"] if c["id"] in plan]}
    return [first, *turns[1:]]


def _run(
    analytics_dsn: str,
    app_dsn: str,
    run_id: str,
    plan: list[str],
    orchestration: Orchestration = "single",
    limits: RunLimits | None = None,
) -> RunDetail:
    turns = _sample_turns(plan)
    if orchestration == "specialists":
        turns = specialist_turns(turns)
    provider = RecordingProvider(run_id, turns)
    deps = RunDependencies(
        gateway=LLMGateway(provider, MOCK_MODEL),
        llm_provider="mock",
        llm_model=MOCK_MODEL,
        connect=lambda: psycopg.connect(analytics_dsn),
        embedder=HashingEmbedder(),
        limits=limits or RunLimits(),
        tool_gateway=ToolGateway(
            connect=lambda: psycopg.connect(app_dsn), embedder=HashingEmbedder()
        ),
        orchestration=orchestration,
    )
    request = TaskRequest(
        run_id=run_id, tenant_id="demo-a", user_id="user-a-analyst", task_text=TASK
    )
    return asyncio.run(run_task(request, deps))


def _subjects(detail: RunDetail) -> list[tuple[str, str]]:
    return [
        (d.subject, d.reason_code)
        for d in detail.policy_decisions
        if d.subject.startswith("tool_call:")
    ]


@pytest.mark.integration
def test_a_sales_only_plan_also_searches_documents(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    detail = _run(analytics_dsn, app_dsn, "feat028-sales-only", ["call-1"])

    assert detail.tool_calls_executed == 2
    assert _subjects(detail) == [
        ("tool_call:call-1:get_sales_summary", "ALLOWLISTED"),
        (FALLBACK_SUBJECT, "ALLOWLISTED"),
    ]
    documents = [item.id for item in detail.evidence if item.kind == "document"]
    assert documents
    assert set(documents) & set(detail.context.included_evidence_ids)


@pytest.mark.integration
def test_a_plan_that_searches_also_runs_the_added_search(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    detail = _run(analytics_dsn, app_dsn, "feat028-searches", ["call-1", "call-2"])

    assert detail.tool_calls_executed == 3
    assert _subjects(detail)[-1] == (FALLBACK_SUBJECT, "ALLOWLISTED")


@pytest.mark.integration
def test_no_fallback_when_the_plan_used_the_tool_call_budget(
    seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    detail = _run(
        analytics_dsn,
        app_dsn,
        "feat028-budget",
        ["call-1"],
        limits=RunLimits(max_tool_calls=1),
    )

    assert detail.tool_calls_executed == 1
    assert FALLBACK_SUBJECT not in dict(_subjects(detail))
    assert not [item for item in detail.evidence if item.kind == "document"]


@pytest.mark.integration
def test_specialists_are_unchanged(seeded_db: str, analytics_dsn: str, app_dsn: str) -> None:
    detail = _run(analytics_dsn, app_dsn, "feat028-specialists", ["call-1"], "specialists")

    assert detail.tool_calls_executed == 1
    assert FALLBACK_SUBJECT not in dict(_subjects(detail))
