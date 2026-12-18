from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from backend import analysis
from backend.main import app
from backend.report import repository_report


def test_recorded_and_target_are_separate():
    sample = analysis.analyze("weather-cli")
    original = deepcopy(sample)
    report = repository_report(sample, "3.9.0")
    assert sample == original
    assert report["verdict"] == "blocked" and report["tests"] == "untested"
    assert report["counts"] == {"blocked": 3, "match": 4, "inactive": 0, "unknown": 0}
    assert report["target"]["project_match"] is None
    assert report["recorded"]["packages"]["click"]["status"] == "match"
    rows = report["target"]["packages"]
    assert rows["colorama"]["status"] == "match"
    assert rows["idna"]["path"] == ["weather-cli", "requests", "idna"]
    assert {
        key for key, row in rows.items() if row["issues"] == ["python_excluded"]
    } == {"click", "idna", "urllib3"}
    assert repository_report(sample, "3.12.10")["verdict"] == "incomplete"


def test_project_exclusion_without_package_exclusions():
    sample = analysis.analyze("markdown-viewer")
    report = repository_report(sample, "3.10.0")
    assert report["target"]["project_match"] is False
    assert report["counts"]["match"] == 4
    assert report["verdict"] == "blocked"
    assert repository_report(sample, "3.11.0")["verdict"] == "no_exclusions"


def test_markers_recomputed_from_original_declarations():
    sample = analysis.analyze("weather-cli")
    sample["content"] = (
        'requests==2.32.5 ; python_version >= "3.11"\nclick==8.2.1\nnew-lib ; python_full_version < "3.11.1"'
    )
    sample["nodes"][1]["requires_dist"].append(
        'adapter ; implementation_version < "3.11.1"'
    )
    report = repository_report(sample, "3.10.9")
    target = report["target"]
    assert report["recorded"]["packages"]["requests"]["status"] == "match"
    assert target["packages"]["requests"]["status"] == "inactive"
    assert target["packages"]["urllib3"]["status"] == "inactive"
    assert target["packages"]["adapter"]["path"] == ["weather-cli", "click", "adapter"]
    assert target["packages"]["new-lib"]["issues"] == ["missing_package"]
    assert report["counts"]["unknown"] == 2 and report["verdict"] == "incomplete"
    assert any(e["target"] == "requests" for e in target["inactive_requirements"])
    assert "new-lib" not in report["recorded"]["packages"]


def test_cycles_and_multiple_parents_preserve_pin_evidence():
    sample = analysis.analyze("weather-cli")
    nodes = {n["id"]: n for n in sample["nodes"]}
    nodes["click"]["requires_dist"].append('idna<3 ; python_version < "3.11"')
    nodes["idna"]["requires_dist"].append("click")
    nodes["urllib3"]["requires_python"] = None
    report = repository_report(sample, "3.9.0")
    rows = report["target"]["packages"]
    assert rows["urllib3"]["issues"] == ["missing_bound"]
    assert rows["idna"]["issues"] == ["version_conflict", "python_excluded"]
    assert {e["source"] for e in rows["idna"]["incoming"] if not e["matches"]} == {
        "click"
    }
    assert len(rows["click"]["incoming"]) == 2
    assert report["recorded"]["packages"]["idna"]["issues"] == []


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DECAYLAB_DB", str(tmp_path / "history.db"))
    with TestClient(app) as client:
        yield client


PATH = "/api/runtime/report"
REQUEST = {"sample": "weather-cli", "target": "3.8.0"}


def test_history_reads_persisted_snapshot(client, monkeypatch):
    saved = client.post("/api/analyses", json={"sample": "weather-cli"}).json()
    monkeypatch.setattr(analysis, "SAMPLES", {})
    payload = {
        **REQUEST,
        "analysis_id": saved["id"],
        "captured": saved["provenance"]["captured"],
    }
    report = client.post(PATH, json=payload).json()
    assert report["counts"]["blocked"] == 4
    assert report["analysis_id"] == saved["id"]
    assert (
        client.post(PATH, json={**payload, "sample": "markdown-viewer"}).status_code
        == 409
    )
    assert client.get("/api/analyses/" + str(saved["id"])).json() == saved
    assert len(client.get("/api/analyses").json()) == 1


@pytest.mark.parametrize(
    ("patch", "status"),
    [
        ({"target": "3.9"}, 422),
        ({"target": "3.12.0rc1"}, 422),
        ({"sample": "../private"}, 404),
        ({"analysis_id": 99}, 404),
        ({"captured": "stale"}, 409),
        ({"url": "https://example.com"}, 422),
    ],
)
def test_invalid_requests(client, patch, status):
    assert client.post(PATH, json={**REQUEST, **patch}).status_code == status
    assert not client.get("/api/analyses").json()
