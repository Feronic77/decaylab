import json
from pathlib import Path

import pytest

from scripts import run_trials as runner

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("failures", [2, 7])
def test_snapshot_replace_retries_are_atomic_and_bounded(
    tmp_path, monkeypatch, failures
):
    path = tmp_path / "run.json"
    runner.save(path, {"state": "running"})
    replace = Path.replace
    calls = 0

    def busy(source, target):
        nonlocal calls
        calls += 1
        assert json.loads(target.read_bytes())["state"] == "running"
        if calls <= failures:
            raise PermissionError("File in use")
        return replace(source, target)

    monkeypatch.setattr(Path, "replace", busy)
    monkeypatch.setattr(runner, "sleep", lambda delay: None)
    if failures == 7:
        with pytest.raises(PermissionError):
            runner.save(path, {"state": "completed"})
        assert calls == 7 and json.loads(path.read_bytes())["state"] == "running"
    else:
        runner.save(path, {"state": "completed"})
        assert calls == 3 and json.loads(path.read_bytes())["state"] == "completed"


def test_reviewed_recording_matches_cases():
    report = json.loads((ROOT / "frontend/src/label-trials.json").read_bytes())
    assert (
        report["fixture_sha256"]
        == runner.source_digest()
        == (ROOT / "lab/reviewed.sha256").read_text().strip()
    )
    pins = json.loads((ROOT / "lab/cases.json").read_bytes())
    trials = {trial["case"]: trial for trial in report["trials"]}
    assert set(trials) == set(pins) == set(runner.EXPECTED)
    for case, trial in trials.items():
        assert trial["status"] == runner.EXPECTED[case]
        assert trial["comparison"] == runner.comparison(trials["baseline"], trial)
        assert list(trial["pins"].values()) == pins[case]
        if trial["install"]["exit"]:
            assert trial["tests"] is None
        else:
            assert len(trial["artifacts"]) == 2
            assert len(trial["tests"]["collected"]) == (0 if case == "no-tests" else 2)
    assert "ResolutionImpossible" in trials["conflict"]["install"]["log"]
    assert (
        "requires a different Python" in trials["unsupported-python"]["install"]["log"]
    )
    assert "No matching distribution" in trials["unavailable"]["install"]["log"]
    assert report["timeout_probe"]["status"] == "timeout"


def test_bad_baseline_and_coverage_are_inconclusive():
    passing = {
        "status": "passed",
        "tests": {"collected": ["a"], "counts": {"skipped": 0}},
    }
    assert runner.comparison({"status": "test_failed"}, passing) == "inconclusive"
    assert (
        runner.comparison(passing, {"status": "passed", "tests": {"collected": ["b"]}})
        == "inconclusive"
    )
    assert (
        runner.comparison(
            passing,
            {
                "status": "passed",
                "tests": {"collected": ["a"], "counts": {"skipped": 1}},
            },
        )
        == "inconclusive"
    )


@pytest.mark.parametrize(
    "case,image", [("other", "sha256:" + "a" * 64), ("baseline", "latest")]
)
def test_reject_unreviewed_input(case, image):
    with pytest.raises(ValueError):
        runner.execute(image, case)


def test_cleanup_when_inspection_fails(monkeypatch):
    calls = []

    def fake_docker(op, *args, **kwargs):
        calls.append(op)
        if op == "inspect":
            raise RuntimeError("failed inspection")
        if op == "ps" and "rm" not in calls:
            return "id"
        return ""

    monkeypatch.setattr(runner, "docker", fake_docker)
    with pytest.raises(RuntimeError, match="failed inspection"):
        runner.execute("sha256:" + "a" * 64, "baseline")
    assert calls == ["create", "inspect", "ps", "rm", "ps"]
