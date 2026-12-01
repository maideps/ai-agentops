"""feat-025 (FR-012, NFR-006, NFR-007): rejected citations are recorded, and live cases can be
rerun one by one.

Live run 6 rejected every specialist finding in five cases, but the citation policy recorded only
which findings it denied, so the reports could not say which ids the model had cited. Offline
tests stub the run; integration tests run the real workflow with the mock model on missing-04,
whose scripted report cites two ids the run never saw.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from agentops_agents.policy import enforce_citations
from agentops_agents.state import Finding, PolicyDecision, Report
from agentops_evals import __main__ as cli
from agentops_evals.corpus import load_corpus

INVENTED = ["sales:demo-a:999:EMEA:2026-Q3", "doc-a-unknown#0"]


def test_a_denial_lists_only_the_citations_missing_from_context() -> None:
    report = Report(
        summary="s",
        findings=[
            Finding(claim="kept", citations=["sales:1", "doc-a#0"]),
            Finding(claim="one bad", citations=["sales:1", "doc-a#9"]),
            Finding(claim="two bad", citations=["doc-x", "sales:1", "doc-y#2"]),
        ],
    )
    kept, decisions = enforce_citations(report, {"sales:1", "doc-a#0"})

    assert [f.claim for f in kept.findings] == ["kept"]
    assert [(d.subject, d.reason_code, d.citations) for d in decisions] == [
        ("finding:0", "CITATIONS_SUPPORTED", []),
        ("finding:1", "UNSUPPORTED_CITATION", ["doc-a#9"]),
        ("finding:2", "UNSUPPORTED_CITATION", ["doc-x", "doc-y#2"]),
    ]


def test_other_decisions_leave_citations_empty() -> None:
    assert (
        PolicyDecision(subject="t", decision="deny", reason_code="TOOL_NOT_ALLOWED").citations == []
    )


def test_an_unknown_case_id_is_a_usage_error_before_anything_runs(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def must_not_run(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("nothing may run")

    monkeypatch.setattr(cli, "run_corpus", must_not_run)
    monkeypatch.setattr(cli, "run_benchmark", must_not_run)
    monkeypatch.setattr(cli, "_live_provider", must_not_run)
    for command in ("run", "benchmark"):
        with pytest.raises(SystemExit) as raised:
            cli.main([command, "--case", "normal-01", "--case", "no-such-case"])
        assert raised.value.code == 2
        assert "unknown --case id: no-such-case" in capsys.readouterr().err


@pytest.fixture
def databases(
    monkeypatch: pytest.MonkeyPatch, seeded_db: str, analytics_dsn: str, app_dsn: str
) -> None:
    monkeypatch.setenv("ANALYTICS_DATABASE_URL", analytics_dsn)
    monkeypatch.setenv("APP_DATABASE_URL", app_dsn)


@pytest.mark.integration
@pytest.mark.usefixtures("databases")
def test_a_case_filtered_corpus_run_records_the_rejected_citations(tmp_path: Path) -> None:
    out = tmp_path / "evals.json"
    assert cli.main(["run", "--case", "missing-04", "--case", "normal-01", "--out", str(out)]) == 0

    report = json.loads(out.read_text(encoding="utf-8"))
    results = {r["case_id"]: r for r in report["results"]}
    assert sorted(results) == ["missing-04", "normal-01"]
    assert report["total"] == 2
    assert results["missing-04"]["observed"]["rejected_citations"] == INVENTED
    assert results["normal-01"]["observed"]["rejected_citations"] == []
    assert report["dataset_version"] == load_corpus().dataset_version


@pytest.mark.integration
@pytest.mark.usefixtures("databases")
def test_a_case_filtered_benchmark_records_the_rejected_citations(tmp_path: Path) -> None:
    cli.main(["benchmark", "--case", "missing-04", "--out-dir", str(tmp_path)])

    report = json.loads((tmp_path / "results-mock.json").read_text(encoding="utf-8"))
    assert [(r["case_id"], r["orchestration"]) for r in report["runs"]] == [
        ("missing-04", "single"),
        ("missing-04", "specialists"),
    ]
    assert [r["rejected_citations"] for r in report["runs"]] == [INVENTED, INVENTED]
