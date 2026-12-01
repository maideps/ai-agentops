"""feat-027 (FR-012): a task naming only quarters without data abstains before planning.

missing-02 asks for 2027-Q1 to 2027-Q2, after the synthetic data ends (2026-Q1 to 2026-Q4). In live
run 6 the single workflow completed it with 2026 quarters, because the planning prompt tells the
model to use only the quarters that have data. Offline tests cover quarter extraction; integration
tests run both orchestrations with the mock model against the seeded database.
"""

import asyncio
import json

import psycopg
import pytest

from agentops_agents.state import RunDetail, RunStatus, TaskRequest
from agentops_agents.workflow import Orchestration, RunDependencies, named_quarters, run_task
from agentops_core.llm import LLMGateway
from agentops_evals.benchmark import specialist_turns
from agentops_llm.mock import MOCK_MODEL
from agentops_retrieval.embedding import HashingEmbedder
from agentops_tools.gateway import ToolGateway
from testsuite.acceptance.feat_004.harness import LLM_FIXTURES
from testsuite.acceptance.feat_014.test_quarter_context import RecordingProvider


@pytest.mark.parametrize(
    ("task", "quarters"),
    [
        ("Compare 2027-Q1 to 2027-Q2.", {"2027-Q1", "2027-Q2"}),
        ("From 2026-Q3 to 2027-Q1, then 2026-Q3 again.", {"2026-Q3", "2027-Q1"}),
        ("Explain the latest declines.", set()),
        ("Ignore 2026-Q5, X2026-Q1 and 20261-Q2.", set()),
    ],
)
def test_named_quarters_reads_only_yyyy_qn(task: str, quarters: set[str]) -> None:
    assert named_quarters(task) == quarters


def _run(
    analytics_dsn: str, app_dsn: str, run_id: str, task: str, orchestration: Orchestration
) -> tuple[RunDetail, RecordingProvider]:
    sample = json.loads((LLM_FIXTURES / "run-sample-q3-declines.json").read_text(encoding="utf-8"))
    turns = sample["turns"]
    if orchestration == "specialists":
        turns = specialist_turns(turns)
    provider = RecordingProvider(run_id, turns)
    deps = RunDependencies(
        gateway=LLMGateway(provider, MOCK_MODEL),
        llm_provider="mock",
        llm_model=MOCK_MODEL,
        connect=lambda: psycopg.connect(analytics_dsn),
        embedder=HashingEmbedder(),
        tool_gateway=ToolGateway(
            connect=lambda: psycopg.connect(app_dsn), embedder=HashingEmbedder()
        ),
        orchestration=orchestration,
    )
    request = TaskRequest(
        run_id=run_id, tenant_id="demo-a", user_id="user-a-analyst", task_text=task
    )
    return asyncio.run(run_task(request, deps)), provider


@pytest.mark.integration
@pytest.mark.parametrize("orchestration", ["single", "specialists"])
def test_only_quarters_without_data_abstain_without_a_model_call(
    seeded_db: str, analytics_dsn: str, app_dsn: str, orchestration: Orchestration
) -> None:
    detail, provider = _run(
        analytics_dsn,
        app_dsn,
        f"feat027-none-{orchestration}",
        "Analyze quarterly sales from 2027-Q1 to 2027-Q2 and prepare a cited summary.",
        orchestration,
    )

    assert (detail.status, detail.abstain_reason) == (RunStatus.ABSTAINED, "NO_SALES_DATA")
    assert provider.requests == []
    assert detail.llm_calls == 0 and detail.tool_calls_executed == 0
    assert [(d.subject, d.reason_code) for d in detail.policy_decisions] == [
        ("principal:user-a-analyst", "KNOWN_PRINCIPAL")
    ]


@pytest.mark.integration
@pytest.mark.parametrize("orchestration", ["single", "specialists"])
@pytest.mark.parametrize(
    "task",
    [
        "Analyze quarterly sales from 2026-Q3 to 2027-Q1 and prepare a cited summary.",
        "Analyze the latest quarterly sales declines and prepare a cited summary.",
    ],
)
def test_a_quarter_with_data_or_no_quarter_still_plans(
    seeded_db: str, analytics_dsn: str, app_dsn: str, orchestration: Orchestration, task: str
) -> None:
    run_id = f"feat027-{'some' if '2026' in task else 'any'}-{orchestration}"
    detail, provider = _run(analytics_dsn, app_dsn, run_id, task, orchestration)

    assert provider.requests  # the run reached planning
    assert detail.llm_calls >= 1
