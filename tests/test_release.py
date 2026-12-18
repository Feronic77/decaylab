import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import history, trial_history
from backend.main import MAX_API_BYTES, app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DECAYLAB_DB", str(tmp_path / "db"))
    monkeypatch.setenv("DECAYLAB_TRIAL_RUNS", str(tmp_path))
    with TestClient(app) as client:
        yield client


def test_api_headers_and_validation_privacy(client):
    result = client.post("/api/github", json={"url": "private-value" * 20})
    assert result.status_code == 422 and "private-value" not in result.text
    for response in (
        result,
        client.get("/api/analyses"),
        client.get("/api/analyses/1"),
    ):
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["referrer-policy"] == "no-referrer"
    assert (
        client.get("/api/samples", headers={"Host": "example.invalid"}).status_code
        == 400
    )


def test_json_body_limit_before_validation(client):
    prefix = b'{"sample":"weather-cli"}'
    body = prefix.ljust(MAX_API_BYTES)
    headers = {"content-type": "application/json"}
    assert (
        client.post(
            "/api/analyses", content=iter([body, b" "]), headers=headers
        ).status_code
        == 413
    )
    assert client.get("/api/analyses").json() == []
    assert (
        client.post("/api/analyses", content=body, headers=headers).status_code == 201
    )


def test_large_missing_id_is_handled(client):
    key = 2**63
    assert client.get(f"/api/analyses/{key}").status_code == 404
    assert (
        client.post(
            "/api/runtime/report",
            json={"sample": "weather-cli", "target": "3.12.0", "analysis_id": key},
        ).status_code
        == 404
    )


def test_storage_failure_does_not_disclose_path(client, monkeypatch):
    def fail():
        raise sqlite3.OperationalError("private/path")

    with monkeypatch.context() as patch:
        patch.setattr(history, "connect", fail)
        result = client.post("/api/analyses", json={"sample": "weather-cli"})
        assert result.status_code == 503 and "private" not in result.text
        assert client.get("/api/samples/weather-cli").status_code == 200
    assert client.get("/api/analyses").json() == []


def test_concurrent_saves_survive_restart(client):
    def save(i):
        name = ("weather-cli", "markdown-viewer")[i % 2]
        result = client.post("/api/analyses", json={"sample": name})
        assert result.status_code == 201
        return result.json()

    with ThreadPoolExecutor(max_workers=4) as pool:
        saved = list(pool.map(save, range(12)))
    assert len({row["id"] for row in saved}) == 12
    with TestClient(app) as reopened:
        for row in saved:
            assert reopened.get(f"/api/analyses/{row['id']}").json() == row


def test_summary_refresh_and_eviction(client, tmp_path):
    key = "b" * 32
    path = tmp_path / f"{key}.json"
    demo = json.loads(Path("frontend/src/label-trials.json").read_bytes())
    demo.update(
        id=key,
        mode="matrix",
        runtime="3.12",
        state="running",
        stage="running",
        total=9,
        updated=demo["recorded"],
    )
    path.write_bytes(json.dumps(demo).encode())
    assert client.get("/api/trials").json()[0]["state"] == "running"
    hits = trial_history._summary.cache_info().hits
    assert client.get("/api/trials").json()[0]["id"] == key
    assert trial_history._summary.cache_info().hits > hits
    replacement = tmp_path / "temp"
    demo["state"] = "completed"
    replacement.write_bytes(json.dumps(demo).encode())
    replacement.replace(path)
    assert client.get("/api/trials").json()[0]["state"] == "completed"
    path.write_bytes(b"incomplete")
    assert client.get("/api/trials").json() == []
    path.unlink()
    assert client.get("/api/trials").json() == []
