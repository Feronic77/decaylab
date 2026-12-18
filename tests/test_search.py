import json
from itertools import product
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from scripts import repair_search as search
from scripts import run_trials as runner

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "lab/cases.json").read_bytes())
RECORD = json.loads((ROOT / "frontend/src/label-trials.json").read_bytes())
TRIALS = {r["case"]: r for r in RECORD["trials"]}


def test_catalog_constraints():
    assert search.candidates(CATALOG) == [
        "repair-core",
        "repair-adapter",
        "upgrade-both",
    ]


@pytest.mark.parametrize("size", [1, 2, 4, 6])
def test_layered_generation_equals_exhaustive(size):
    actual = list(search.configurations(("1",) * size, [["2", "3"]] * size))
    reference = set(product(("1", "2", "3"), repeat=size)) - {("1",) * size}
    assert set(actual) == reference and len(actual) == len(reference)
    distances = [size - pins.count("1") for pins in actual]
    assert distances == sorted(distances)


def test_minimum_repairs_for_all_outcomes_and_budgets():
    names = search.candidates(CATALOG)
    for budget in range(1, 4):
        for passes in product([False, True], repeat=budget):
            runs = [TRIALS["baseline"], TRIALS["regression"]]
            costs = {}
            for case, passed in zip(names[:budget], passes, strict=True):
                runs.append(
                    {
                        **TRIALS[case],
                        "comparison": "passed" if passed else "install_failed",
                    }
                )
                if passed:
                    costs[case] = sum(
                        a != b
                        for a, b in zip(
                            CATALOG[case], CATALOG["regression"], strict=True
                        )
                    )
            expected = {
                key for key, value in costs.items() if value == min(costs.values())
            }
            result = search.recommend(runs, budget, len(names))
            assert {r["case"] for r in result["repairs"]} == expected
            assert result["tested"] == budget
            assert result["status"] == ("found" if expected else "none_found")


@pytest.fixture
def local(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "RUNS", tmp_path)
    monkeypatch.setenv("DECAYLAB_TRIAL_RUNS", str(tmp_path))
    monkeypatch.setenv("DECAYLAB_DB", str(tmp_path / "db"))
    monkeypatch.setattr(runner, "build_image", lambda *args: RECORD["image"])
    monkeypatch.setattr(
        runner, "execute", lambda image, case, **kwargs: dict(TRIALS[case])
    )
    return tmp_path


def test_persistence_and_read_only_history(local):
    first = runner.run("3.12", 1)
    second = runner.run("3.12", 3)
    assert first["id"] != second["id"]
    assert len(first["trials"]) == 3 and len(first["search"]["repairs"]) == 1
    assert len(second["trials"]) == 5 and len(second["search"]["repairs"]) == 2
    (local / ("a" * 32 + ".json")).write_text("broken")
    for key, override in [
        ("b", {"recorded": 12}),
        ("c", {"trials": [{}]}),
        ("d", {"search": {"repairs": None}}),
    ]:
        (local / (key * 32 + ".json")).write_text(
            json.dumps({**first, "id": key * 32, **override})
        )
    with TestClient(app) as client:
        assert [r["id"] for r in client.get("/api/trials").json()] == [
            second["id"],
            first["id"],
        ]
        path = "/api/trials/" + first["id"]
        result = client.get(path)
        assert result.headers["cache-control"] == "no-store"
        assert result.json() == json.loads(json.dumps(first))
        assert client.post(path).status_code == 405
        assert client.get("/api/trials/bad").status_code == 404
        assert client.get("/api/trials/" + "a" * 32).status_code == 404


@pytest.mark.parametrize("problem", ["baseline", "regression"])
def test_search_stops_without_reproduced_failure(local, monkeypatch, problem):
    def fake(image, case, **kw):
        return {**TRIALS[case], "status": "untested" if case == problem else "passed"}

    monkeypatch.setattr(runner, "execute", fake)
    result = runner.run("3.12", 3)
    assert result["search"]["status"] == "inconclusive"
    assert not result["search"]["repairs"] and result["search"]["tested"] == 0


def test_cancel_preserves_partial_run(local, monkeypatch):
    def fake(image, case, cancel, progress):
        progress("running")
        if case == "regression":
            path = next(local.glob("*.json"))
            assert json.loads(path.read_bytes())["stage"] == "running"
            runner.request_cancel(path.stem)
            cancel()
        return dict(TRIALS[case])

    monkeypatch.setattr(runner, "execute", fake)
    result = runner.run("3.12", 2)
    assert result["state"] == "cancelled" and "search" not in result
    assert len(result["trials"]) == 1 and not list(local.glob("*.cancel"))
    with pytest.raises(ValueError):
        runner.request_cancel(result["id"])


def test_failed_run_can_be_retried(local, monkeypatch):
    with monkeypatch.context() as patch:

        def fail(*args):
            raise RuntimeError("private error")

        patch.setattr(runner, "build_image", fail)
        with pytest.raises(RuntimeError):
            runner.run("3.12", 2)
    evidence = next(local.glob("*.json")).read_text()
    assert "private error" not in evidence and json.loads(evidence)["state"] == "failed"
    assert runner.run("3.12", 2)["state"] == "completed"
    assert len(list(local.glob("*.json"))) == 2


@pytest.mark.parametrize("runtime,budget", [("3.14", 1), ("3.12", 0), ("3.13", 4)])
def test_limits(local, runtime, budget):
    with pytest.raises(ValueError):
        runner.run(runtime, budget)
    assert not list(local.glob("*.json"))
