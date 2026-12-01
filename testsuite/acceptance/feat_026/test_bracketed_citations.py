"""feat-026 (FR-012): bracketed citations of context evidence are accepted.

The report prompt shows each evidence id as ``[id]``. In live run 6 and the feat-025 rerun the
model sometimes copied the brackets, and the exact-match citation policy dropped findings whose
evidence was in context. Offline tests drive the output policy node; integration tests run the
sample task through both orchestrations with every scripted report citation bracketed.
"""

import asyncio
import json
from typing import Any

import psycopg
import pytest

from agentops_agents import workflow
from agentops_agents.state import AgentRunState, RunStatus, TaskRequest
from agentops_agents.workflow import Orchestration, RunDependencies, run_task
from agentops_core.llm import LLMGateway
from agentops_evals.benchmark import specialist_turns
from agentops_llm.mock import MOCK_MODEL
from agentops_retrieval.embedding import HashingEmbedder
from agentops_tools.gateway import ToolGateway
from testsuite.acceptance.feat_004.harness import LLM_FIXTURES, SAMPLE_TASK
from testsuite.acceptance.feat_014.test_quarter_context import RecordingProvider

CONTEXT = ["sales:demo-a:101:EMEA:2026-Q3", "doc-b-supplier-policy#0"]


def _no_database() -> psycopg.Connection:
    raise AssertionError("the output policy must not open a database")


def _policy(findings: list[dict[str, Any]]) -> dict[str, Any]:
    deps = RunDependencies(
        gateway=LLMGateway(RecordingProvider("feat026", []), MOCK_MODEL),
        llm_provider="mock",
        llm_model=MOCK_MODEL,
        connect=_no_database,
        embedder=HashingEmbedder(),
    )
    state: AgentRunState = {
        "run_id": "feat026",
        "context": {"included_evidence_ids": CONTEXT},
        "draft_report": {"summary": "s", "findings": findings},
    }
    return asyncio.run(workflow._Run(deps, None, 0.0).output_policy(state))


@pytest.mark.parametrize(
    "citations",
    [
        ["[doc-b-supplier-policy#0]"],
        [" [ doc-b-supplier-policy#0 ] "],
        ["[sales:demo-a:101:EMEA:2026-Q3]", "doc-b-supplier-policy#0"],
    ],
)
def test_bracketed_citations_of_context_ids_are_kept_and_stored_bare(citations: list[str]) -> None:
    result = _policy([{"claim": "Returns need proof.", "citations": citations}])

    assert "status" not in result
    stored = result["report"]["findings"][0]["citations"]
    assert stored == [c.strip().strip("[]").strip() for c in citations]
    assert set(stored) <= set(CONTEXT)
    assert result["policy_decisions"][-1]["reason_code"] == "CITATIONS_SUPPORTED"


@pytest.mark.parametrize(
    "citation",
    [
        "[[doc-b-supplier-policy#0]]",
        "(doc-b-supplier-policy#0)",
        "doc-b-supplier-policy#0]",
        "[doc-b-unknown#0]",
        "[]",
    ],
)
def test_other_forms_and_ids_outside_context_are_still_rejected(citation: str) -> None:
    result = _policy([{"claim": "Returns need proof.", "citations": [citation]}])

    assert result["status"] == RunStatus.ABSTAINED.value
    assert result["abstain_reason"] == "NO_SUPPORTED_FINDINGS"
    decision = result["policy_decisions"][-1]
    assert (decision["reason_code"], decision["citations"]) == ("UNSUPPORTED_CITATION", [citation])


def test_prompts_are_unchanged() -> None:
    assert workflow.prompt_version("single") == "6f3fa74b139d"
    assert workflow.prompt_version("specialists") == "d47975574069"


def _bracketed(turns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    report = json.loads(turns[-1]["text"])
    for finding in report["findings"]:
        finding["citations"] = [f"[{c}]" for c in finding["citations"]]
    return [*turns[:-1], {"text": json.dumps(report)}]


def _run(
    analytics_dsn: str, app_dsn: str, run_id: str, turns: list[dict[str, Any]], o: Orchestration
) -> Any:
    deps = RunDependencies(
        gateway=LLMGateway(RecordingProvider(run_id, turns), MOCK_MODEL),
        llm_provider="mock",
        llm_model=MOCK_MODEL,
        connect=lambda: psycopg.connect(analytics_dsn),
        embedder=HashingEmbedder(),
        tool_gateway=ToolGateway(
            connect=lambda: psycopg.connect(app_dsn), embedder=HashingEmbedder()
        ),
        orchestration=o,
    )
    request = TaskRequest(
        run_id=run_id, tenant_id="demo-a", user_id="user-a-analyst", task_text=SAMPLE_TASK
    )
    return asyncio.run(run_task(request, deps))


@pytest.mark.integration
@pytest.mark.parametrize("orchestration", ["single", "specialists"])
def test_a_bracketed_report_completes_like_a_bare_one(
    seeded_db: str, analytics_dsn: str, app_dsn: str, orchestration: Orchestration
) -> None:
    sample = json.loads((LLM_FIXTURES / "run-sample-q3-declines.json").read_text(encoding="utf-8"))
    turns = sample["turns"]
    if orchestration == "specialists":
        turns = specialist_turns(turns)

    bare = _run(analytics_dsn, app_dsn, f"feat026-bare-{orchestration}", turns, orchestration)
    bracketed = _run(
        analytics_dsn, app_dsn, f"feat026-brk-{orchestration}", _bracketed(turns), orchestration
    )

    assert bare.status is bracketed.status is RunStatus.COMPLETED
    assert bracketed.report == bare.report
    assert [(d.subject, d.reason_code) for d in bracketed.policy_decisions] == [
        (d.subject, d.reason_code) for d in bare.policy_decisions
    ]
