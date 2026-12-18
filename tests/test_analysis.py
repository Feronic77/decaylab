import json
import shutil

import pytest
from fastapi.testclient import TestClient

from backend import analysis, history
from backend.main import app


def test_windows_markers_and_direct_dependencies():
    data = analysis.analyze("weather-cli")
    assert data["tests"] == "untested"
    nodes = {n["id"]: n for n in data["nodes"]}
    assert len(nodes) == 7
    assert {key for key, n in nodes.items() if n["direct"]} == {"requests", "click"}
    assert nodes["colorama"]["path"] == ["weather-cli", "click", "colorama"]
    assert nodes["charset-normalizer"]["dependents"] == ["requests"]
    assert data["runtime_match"] is None
    assert all(e["matches"] for e in data["edges"])
    assert not data["cycles"]


def test_project_metadata():
    data = analysis.analyze("markdown-viewer")
    assert data["runtime_match"] is True
    assert data["requires_python"] == ">=3.11"
    assert next(n for n in data["nodes"] if n["id"] == "mdurl")["path"] == [
        "markdown-viewer",
        "rich",
        "markdown-it-py",
        "mdurl",
    ]


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        ("setup.py", ""),
        ("pyproject.toml", '[project]\ndynamic=["dependencies"]'),
        ("pyproject.toml", "[project]\ndependencies=42"),
    ],
)
def test_unsupported(filename, content):
    with pytest.raises(ValueError):
        analysis.manifest_entries(filename, content)


def test_mismatch_and_cycle():
    snapshot = json.loads(
        (analysis.ROOT / "samples/weather-cli/resolution.json").read_bytes()
    )
    snapshot["packages"][0]["requires_python"] = ">=3.13"
    snapshot["packages"][1]["requires_dist"].append("requests")
    snapshot["packages"][0]["requires_dist"].append("click<8")
    data = analysis.build_graph(
        "weather-cli", "requirements.txt", "requests==2.32.5", snapshot
    )
    assert data["cycles"] == [["click", "requests"]]
    assert data["nodes"][0]["runtime_match"] is False
    assert [e["requirement"] for e in data["edges"] if not e["matches"]] == ["click<8"]


@pytest.mark.parametrize(
    "bad",
    ["-r other.txt", "missing", "click[extra]", "click @ https://example.org/file.whl"],
)
def test_reject_incomplete_or_unsafe(bad):
    snapshot = json.loads(
        (analysis.ROOT / "samples/weather-cli/resolution.json").read_bytes()
    )
    with pytest.raises(ValueError):
        analysis.build_graph("weather-cli", "requirements.txt", bad, snapshot)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DECAYLAB_DB", str(tmp_path / "test.sqlite"))
    with TestClient(app) as client:
        yield client


def test_history_and_validation(client):
    history.migrate()
    assert client.get("/api/samples").json() == analysis.SAMPLES
    assert client.get("/api/samples/weather-cli").status_code == 200
    assert client.get("/api/analyses").json() == []
    for name in analysis.SAMPLES:
        saved = client.post("/api/analyses", json={"sample": name})
        assert saved.status_code == 201
        assert client.get(f"/api/analyses/{saved.json()['id']}").json() == saved.json()
    assert [r["sample"] for r in client.get("/api/analyses").json()] == list(
        reversed(analysis.SAMPLES)
    )
    assert client.get("/api/analyses/999").status_code == 404
    assert client.post("/api/analyses", json={"sample": "../secret"}).status_code == 404
    assert (
        client.post(
            "/api/analyses", json={"sample": "weather-cli", "command": "run"}
        ).status_code
        == 422
    )


def test_stale_snapshot(client, tmp_path, monkeypatch):
    shutil.copytree(analysis.ROOT / "samples", tmp_path / "samples")
    monkeypatch.setattr(analysis, "ROOT", tmp_path)
    (tmp_path / "samples/weather-cli/requirements.txt").write_text("click")
    assert (
        client.post("/api/analyses", json={"sample": "weather-cli"}).status_code == 409
    )
    assert client.get("/api/analyses").json() == []
