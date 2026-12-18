"""Rebuild the two fixed Git checkpoints and trim later local matrix evidence."""

import argparse
import ast
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from scripts.run_trials import INPUTS, ROOT, source_digest

COMMITS = (
    "9d29eb16a44a775bdeccf920017db0a4a4b6ffbf",
    "c3da9e3b1d7b06dd33fb045ab4ebc2daf77b076f",
)
ARCHIVE = ROOT / "samples" / "backtest"


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def snapshot(commit: str) -> dict[str, Any]:
    files = {name: git("show", f"{commit}:lab/{name}") for name in INPUTS}
    digest = source_digest(files)
    if digest != git("show", f"{commit}:lab/reviewed.sha256").decode().strip():
        raise ValueError("Unreviewed inputs")
    # Inspect literal metadata only. Never import or execute historical code.
    builder = ast.parse(files["build_wheels.py"])
    wheel = next(
        n for n in builder.body if isinstance(n, ast.FunctionDef) and n.name == "wheel"
    )
    default_node = wheel.args.kw_defaults[0]
    if default_node is None:
        raise ValueError("Missing Python default")
    default = ast.literal_eval(default_node)
    packages: dict[str, dict[str, Any]] = {}
    for node in ast.walk(builder):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "wheel"
        ):
            name, version = map(ast.literal_eval, node.args[:2])
            metadata = {kw.arg: ast.literal_eval(kw.value) for kw in node.keywords}
            packages.setdefault(name.replace("_", "-"), {})[version] = {
                "python": metadata.get("python", default),
                "dependency": metadata.get("dependency"),
            }
    runner = ast.parse(git("show", f"{commit}:scripts/run_trials.py"))
    bases = {"3.12": files["Dockerfile"].decode().splitlines()[0].removeprefix("FROM ")}
    for statement in runner.body:
        if isinstance(statement, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "BASES" for t in statement.targets
        ):
            bases = ast.literal_eval(statement.value)
    return {
        "commit": commit,
        "cutoff": datetime.fromtimestamp(
            int(git("show", "-s", "--format=%ct", commit)), UTC
        ).isoformat(),
        "fixture_sha256": digest,
        "bases": bases,
        "packages": packages,
        "pairs": list(json.loads(files["cases.json"]).values()),
    }


def trim(path: Path, latest: dict[str, Any], runtime: str) -> dict[str, Any]:
    run = json.loads(path.read_bytes())
    if (
        run["state"] != "completed"
        or run["mode"] != "matrix"
        or run["runtime"] != runtime
        or run["base"] != latest["bases"][runtime]
        or run["fixture_sha256"] != latest["fixture_sha256"]
        or datetime.fromisoformat(run["recorded"])
        <= datetime.fromisoformat(latest["cutoff"])
        or len(run["trials"]) != len(latest["pairs"])
    ):
        raise ValueError("Expected a later, matching full matrix")
    rows = []
    for trial, pair in zip(run["trials"], latest["pairs"], strict=True):
        if [trial["pins"][p] for p in ("lab-core", "lab-adapter")] != pair or not trial[
            "python"
        ].startswith(runtime + "."):
            raise ValueError("Matrix differs from checkpoint")
        tests = trial["tests"]
        rows.append(
            {
                "pins": pair,
                "install_exit": trial["install"]["exit"],
                "tests": {key: tests[key] for key in ("exit", "counts", "collected")}
                if tests
                else None,
            }
        )
    return {
        **{
            k: run[k]
            for k in (
                "id",
                "runtime",
                "base",
                "image",
                "recorded",
                "updated",
                "fixture_sha256",
            )
        },
        **{k: run["trials"][0][k] for k in ("python", "pip", "pytest")},
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matrices", type=Path, nargs=2, help="3.12 then 3.13")
    args = parser.parse_args()
    snapshots = [snapshot(c) for c in COMMITS]
    outcomes = [
        trim(path, snapshots[-1], runtime)
        for path, runtime in zip(args.matrices, ("3.12", "3.13"), strict=True)
    ]
    ARCHIVE.mkdir(exist_ok=True)
    for name, data in (("checkpoints", snapshots), ("outcomes", outcomes)):
        (ARCHIVE / f"{name}.json").write_text(
            json.dumps(data, indent=2) + "\n", encoding="utf8", newline="\n"
        )
