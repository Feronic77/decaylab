import json

import pytest
from fastapi.testclient import TestClient

from backend import backtest
from backend.main import app


@pytest.fixture
def archive(tmp_path, monkeypatch):
    snapshots = backtest.checkpoints()
    runs = json.loads((backtest.ARCHIVE / "outcomes.json").read_bytes())
    monkeypatch.setattr(backtest, "ARCHIVE", tmp_path)

    def publish():
        for filename, records in (("checkpoints", snapshots), ("outcomes", runs)):
            (tmp_path / f"{filename}.json").write_text(json.dumps(records))

    publish()
    return snapshots, runs, publish


def test_checkpoint_api():
    client = TestClient(app)
    first, second = client.get("/api/backtests").json()
    assert first["cutoff"] < second["cutoff"]
    assert first["runtimes"] == ["3.12"]
    assert second["runtimes"] == ["3.12", "3.13"]
    assert client.get("/api/backtests/latest/3.12").status_code == 404
    assert client.get(f"/api/backtests/{first['commit']}/3.13").status_code == 404
    for checkpoint in (first, second):
        for version in checkpoint["runtimes"]:
            url = f"/api/backtests/{checkpoint['commit']}/{version}"
            result = client.get(url).json()
            assert result == client.get(url).json()
            assert result["observation"]["recorded"] > checkpoint["cutoff"]
            assert result["scores"]["installation_match"] == {
                "matched": 9,
                "scored": 9,
                "excluded": 0,
            }
            assert result["scores"]["compatibility_match"] == {
                "matched": 7,
                "scored": 8,
                "excluded": 1,
            }
            rows = result["rows"]
            assert rows[1]["estimate"] == "eligible" and rows[1]["outcome"] == "failed"
            assert rows[1]["compatibility_match"] is False
            assert rows[5]["estimate"] == "blocked"
            assert rows[6]["estimate"] == (
                "blocked" if version == "3.12" else "eligible"
            )
            assert rows[7]["estimate"] == "blocked"
            assert rows[-1]["compatibility_match"] is None


def test_future_metadata_and_outcomes_do_not_change_predictions(archive):
    (early, later), runs, publish = archive
    original = backtest.report(early["commit"], "3.12")
    later["packages"]["lab-core"]["99.0"] = {"python": ">=3.10"}
    later["packages"]["lab-core"]["2.0"]["python"] = ">=3.13"
    runs[0]["rows"][1]["tests"] = runs[0]["rows"][0]["tests"]
    publish()
    changed = backtest.report(early["commit"], "3.12")
    assert changed["scores"]["compatibility_match"]["matched"] == 8
    assert backtest.predict(later, "3.12")[7]["estimate"] == "eligible"
    assert changed["checkpoint"] == original["checkpoint"]
    for a, b in zip(changed["rows"], original["rows"], strict=True):
        for key in ("pins", "estimate", "reason"):
            assert a[key] == b[key]


@pytest.mark.parametrize(
    "field",
    ["recorded", "updated", "base", "fixture_sha256", "python", "pins", "baseline"],
)
def test_rejects_bad_pairings(archive, field):
    snapshots, runs, publish = archive
    first = snapshots[0]
    if field in ("recorded", "updated"):
        runs[0][field] = first["cutoff"]
    elif field == "pins":
        runs[0]["rows"][1]["pins"].reverse()
    elif field == "baseline":
        runs[0]["rows"][0]["tests"] = None
    else:
        runs[0][field] = "different"
    publish()
    assert (
        TestClient(app).get(f"/api/backtests/{first['commit']}/3.12").status_code == 409
    )


@pytest.mark.parametrize("issue", ["skipped", "errors", "coverage", "missing"])
def test_uncertain_evidence_excluded(archive, issue):
    snapshots, runs, publish = archive
    tests = runs[0]["rows"][1]["tests"]
    if issue == "missing":
        del snapshots[0]["packages"]["lab-core"]["2.0"]["python"]
    elif issue == "coverage":
        tests["collected"][0] = "different_test"
    else:
        tests["counts"][issue] = 1
    publish()
    result = backtest.report(snapshots[0]["commit"], "3.12")
    assert result["rows"][1]["compatibility_match"] is None
    assert result["scores"]["compatibility_match"]["excluded"] >= 2
