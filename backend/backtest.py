"""Offline metadata predictions and a separate comparison with later trials."""

import json
from datetime import datetime
from typing import Any

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet

from backend.analysis import ROOT

ARCHIVE = ROOT / "samples" / "backtest"
Record = dict[str, Any]


def checkpoints() -> list[Record]:
    return json.loads((ARCHIVE / "checkpoints.json").read_bytes())


def selections() -> list[Record]:
    return [
        {
            "commit": item["commit"],
            "cutoff": item["cutoff"],
            "runtimes": list(item["bases"]),
        }
        for item in checkpoints()
    ]


def estimate(packages: Record, runtime: str, pins: list[str]) -> tuple[str, str]:
    core, adapter = pins
    for name, value in (("lab-core", core), ("lab-adapter", adapter)):
        if name not in packages:
            return "unknown", f"Missing catalog for {name}"
        if value not in packages[name]:
            return "blocked", f"{name} {value} is absent from the closed wheelhouse"
        meta = packages[name][value]
        if not meta.get("python"):
            return "unknown", f"Missing Python metadata for {name}"
        if not SpecifierSet(meta["python"]).contains(runtime):
            return "blocked", f"{name} {value} requires Python {meta['python']}"
    constraint = packages["lab-adapter"][adapter].get("dependency")
    if not constraint:
        return "unknown", "Missing adapter constraint"
    req = Requirement(constraint)
    if req.name != "lab-core" or req.marker or req.url:
        return "unknown", "Unsupported adapter requirement"
    if not req.specifier.contains(core):
        return "blocked", f"Adapter {adapter} requires {constraint}"
    return "eligible", f"Python {runtime} and {constraint} satisfied"


def predict(snapshot: Record, runtime: str) -> list[Record]:
    if runtime not in snapshot["bases"]:
        raise KeyError(runtime)
    predictions = []
    for pins in snapshot["pairs"]:
        verdict, reason = estimate(snapshot["packages"], runtime, pins)
        predictions.append({"pins": pins, "estimate": verdict, "reason": reason})
    return predictions


def observed(row: Record, baseline: list[str]) -> str:
    tests = row["tests"]
    if row["install_exit"] != 0:
        return "install_failed" if tests is None else "unknown"
    if not tests or not tests["collected"]:
        return "untested"
    counts = tests["counts"]
    if (
        tests["collected"] != baseline
        or counts["skipped"]
        or counts["errors"]
        or counts["passed"] + counts["failed"] != len(baseline)
    ):
        return "unknown"
    if tests["exit"] == 0 and counts["failed"] == 0:
        return "passed"
    if tests["exit"] == 1 and counts["failed"]:
        return "failed"
    return "unknown"


def compare(
    snapshot: Record, runtime: str, predictions: list[Record], run: Record
) -> Record:
    start = datetime.fromisoformat(run["recorded"])
    if (
        not datetime.fromisoformat(snapshot["cutoff"])
        < start
        <= datetime.fromisoformat(run["updated"])
        or run["fixture_sha256"] != snapshot["fixture_sha256"]
        or run["base"] != snapshot["bases"][runtime]
        or run["runtime"] != runtime
        or not run["python"].startswith(runtime + ".")
        or [r["pins"] for r in run["rows"]] != snapshot["pairs"]
    ):
        raise ValueError("Unmatched evidence")
    baseline = (run["rows"][0]["tests"] or {}).get("collected", [])
    if observed(run["rows"][0], baseline) != "passed":
        raise ValueError("Invalid baseline")
    rows = []
    for prediction, evidence in zip(predictions, run["rows"], strict=True):
        outcome = observed(evidence, baseline)
        expected = prediction["estimate"]
        known = expected != "unknown"
        eligible = expected == "eligible"
        install_match = eligible == (evidence["install_exit"] == 0) if known else None
        match = (
            eligible == (outcome == "passed")
            if known and outcome in {"passed", "failed", "install_failed"}
            else None
        )
        rows.append(
            {
                **prediction,
                "outcome": outcome,
                "installation_match": install_match,
                "compatibility_match": match,
                "evidence": evidence,
            }
        )
    scores = {}
    for key in ("installation_match", "compatibility_match"):
        scored = [r[key] for r in rows if r[key] is not None]
        scores[key] = {
            "matched": sum(scored),
            "scored": len(scored),
            "excluded": len(rows) - len(scored),
        }
    return {
        "method": "Closed wheelhouse metadata v1",
        "scope": "DecayLab label formatter · controlled fixture replay",
        "limitations": "Both commits share the same packages. Later runs repeat known cases. Metadata eligibility is only a proxy for application compatibility. Untested and uncertain outcomes are excluded from compatibility scoring.",
        "checkpoint": snapshot,
        "observation": {k: v for k, v in run.items() if k != "rows"},
        "scores": scores,
        "rows": rows,
    }


def report(commit: str, runtime: str) -> Record:
    selected = next((item for item in checkpoints() if item["commit"] == commit), None)
    if selected is None:
        raise KeyError(commit)
    predictions = predict(selected, runtime)
    outcomes = json.loads((ARCHIVE / "outcomes.json").read_bytes())
    run = next(item for item in outcomes if item["runtime"] == runtime)
    return compare(selected, runtime, predictions, run)
