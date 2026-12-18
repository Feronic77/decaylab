"""Local-only verification harness for the reviewed DecayLab lab directory."""

import argparse
import json
import re
import subprocess
import tempfile
from collections.abc import Callable
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from time import monotonic, sleep
from typing import TYPE_CHECKING, Any
from uuid import uuid4

if __package__ or TYPE_CHECKING:
    from .repair_search import candidates, recommend
else:
    from repair_search import candidates, recommend

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / ".local" / "trial-runs"
BASES = {
    "3.12": "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016",
    "3.13": "python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7",
}
INPUTS = (
    "Dockerfile",
    ".dockerignore",
    "build_wheels.py",
    "harness.txt",
    "cases.json",
    "trial.py",
    "fixtures/contract.py",
    "fixtures/empty.py",
)


def reviewed_inputs() -> dict[str, bytes]:
    result = {}
    for filename in INPUTS:
        path = ROOT / "lab" / filename
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT / "lab"):
            raise ValueError("Unexpected fixture path")
        result[filename] = path.read_bytes().replace(b"\r\n", b"\n")
    return result


def source_digest(files: dict[str, bytes] | None = None) -> str:
    digest = sha256()
    for filename, body in (files or reviewed_inputs()).items():
        digest.update(filename.encode() + b"\0" + sha256(body).digest())
    return digest.hexdigest()


EXPECTED = {
    "baseline": "passed",
    "regression": "test_failed",
    "repair-core": "passed",
    "repair-adapter": "passed",
    "upgrade-both": "passed",
    "conflict": "install_failed",
    "unsupported-python": "install_failed",
    "unavailable": "install_failed",
    "no-tests": "untested",
}
LIMITS = (
    "--network=none",
    "--read-only",
    "--user=10001:10001",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges:true",
    "--cpus=1",
    "--memory=256m",
    "--memory-swap=256m",
    "--pids-limit=64",
    "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=64m,mode=1777",
    "--log-driver=none",
)


def docker(*args: str, timeout: float = 20) -> str:
    return subprocess.run(
        ["docker", *args],
        check=True,
        timeout=timeout,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    ).stdout.strip()


class Cancelled(Exception):
    pass


def monitored(*args: str, timeout: float, cancel: Callable[[], None]) -> str:
    deadline = monotonic() + timeout
    with subprocess.Popen(
        ["docker", *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
    ) as child:
        try:
            while True:
                cancel()
                remaining = deadline - monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(args, timeout)
                try:
                    stdout, stderr = child.communicate(timeout=min(remaining, 0.15))
                    break
                except subprocess.TimeoutExpired:
                    continue
        except BaseException:
            child.kill()
            child.communicate()
            raise
        if child.returncode:
            raise subprocess.CalledProcessError(child.returncode, args, stdout, stderr)
        return stdout.strip()


def build_image(
    runtime: str, files: dict[str, bytes], cancel: Callable[[], None]
) -> str:
    if source_digest(files) != (ROOT / "lab" / "reviewed.sha256").read_text().strip():
        raise RuntimeError(
            "Fixture files changed. Review before updating the approved digest."
        )
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "image"
        context = Path(tmp) / "lab"
        for file, body in files.items():
            dest = context / file
            dest.parent.mkdir(exist_ok=True, parents=True)
            if file == "Dockerfile":
                if not body.startswith(("FROM " + BASES["3.12"] + "\n").encode()):
                    raise ValueError("Unexpected fixture base")
                body = body.replace(BASES["3.12"].encode(), BASES[runtime].encode(), 1)
            dest.write_bytes(body)
        monitored(
            "build", "--iidfile", str(path), str(context), timeout=240, cancel=cancel
        )
        image = path.read_text().strip()
    if not re.fullmatch("sha256:[0-9a-f]{64}", image):
        raise RuntimeError("Docker did not return an immutable image ID")
    return image


def verify_isolation(info: dict[str, Any]) -> None:
    host = info["HostConfig"]
    config = info["Config"]
    allowed = {
        "PATH",
        "LANG",
        "GPG_KEY",
        "PYTHON_VERSION",
        "PYTHON_SHA256",
        "PYTHONDONTWRITEBYTECODE",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD",
        "HOME",
    }
    if not all(
        (
            config["User"] == "10001:10001",
            all(pair.split("=", 1)[0] in allowed for pair in config["Env"]),
            not host["Privileged"],
            host["ReadonlyRootfs"],
            not host["Binds"],
            all(
                m["Type"] == "tmpfs" and m["Destination"] == "/tmp"
                for m in info["Mounts"]
            ),
            host["NetworkMode"] == "none",
            "ALL" in host["CapDrop"],
            "no-new-privileges:true" in host["SecurityOpt"],
            host["NanoCpus"] == 1000000000,
            host["Memory"] == 256 * 1024 * 1024,
            host["PidsLimit"] == 64,
            "noexec" in host["Tmpfs"]["/tmp"],
        )
    ):
        raise RuntimeError("Trial isolation check failed")


def execute(
    image: str,
    case: str,
    *,
    timeout: float = 40,
    cancel: Callable[[], None] = lambda: None,
    progress: Callable[[str], None] = lambda stage: None,
) -> dict[str, Any]:
    if case not in EXPECTED or not re.fullmatch("sha256:[0-9a-f]{64}", image):
        raise ValueError("Unknown trial or invalid image ID")
    name = "decaylab-trial-" + uuid4().hex
    start = monotonic()
    try:
        cancel()
        docker("create", "--pull=never", "--name", name, *LIMITS, image, case)
        info = json.loads(docker("inspect", name))[0]
        verify_isolation(info)
        cancel()
        progress("running")
        try:
            result = json.loads(
                monitored("start", "-a", name, timeout=timeout, cancel=cancel)
            )
        except subprocess.TimeoutExpired:
            result = {"case": case, "status": "timeout", "tests": None}
        if result["case"] != case:
            raise RuntimeError("Unexpected case in trial output")
        result["elapsed"] = round(monotonic() - start, 4)
        return result
    finally:
        container = docker("ps", "-aq", "--filter", f"name=^/{name}$")
        if container:
            docker("rm", "-f", name)
            if docker("ps", "-aq", "--filter", f"name=^/{name}$"):
                raise RuntimeError("Trial cleanup failed")


def comparison(baseline: dict[str, Any], run: dict[str, Any]) -> str:
    if baseline["status"] != "passed" or baseline["tests"]["counts"]["skipped"]:
        return "inconclusive"
    if run["status"] in ("install_failed", "timeout", "untested", "test_error"):
        return str(run["status"])
    if (
        baseline["tests"]["collected"] != run["tests"]["collected"]
        or run["tests"]["counts"]["skipped"]
    ):
        return "inconclusive"
    if run["status"] == "test_failed":
        return "regression"
    return "passed" if run["status"] == "passed" else "inconclusive"


def save(path: Path, data: dict[str, Any]) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    # Windows readers (including Docker bind mounts) can briefly hold the
    # destination open. Keep publishing atomically, even during retries.
    for delay in (0.01, 0.02, 0.04, 0.08, 0.16, 0.32):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            sleep(delay)
    temporary.replace(path)


def request_cancel(run_id: str) -> None:
    if not re.fullmatch("[a-f0-9]{32}", run_id):
        raise ValueError("Invalid run ID")
    path = RUNS / f"{run_id}.json"
    if not path.is_file() or json.loads(path.read_bytes())["state"] != "running":
        raise ValueError("No active run with this ID")
    path.with_suffix(".cancel").touch()


def run(runtime: str, budget: int | None = None) -> dict[str, Any]:
    if runtime not in BASES or (budget is not None and not 1 <= budget <= 3):
        raise ValueError("Unsupported runtime or candidate budget")
    files = reviewed_inputs()
    options = candidates(json.loads(files["cases.json"]))
    cases = (
        list(EXPECTED)
        if budget is None
        else ["baseline", "regression", *options[:budget]]
    )
    run_id = uuid4().hex
    RUNS.mkdir(parents=True, exist_ok=True)
    path = RUNS / f"{run_id}.json"
    signal = path.with_suffix(".cancel")
    results: list[dict[str, Any]] = []
    report: dict[str, Any] = {
        "id": run_id,
        "recorded": datetime.now(UTC).isoformat(),
        "runtime": runtime,
        "mode": "matrix" if budget is None else "search",
        "budget": budget,
        "base": BASES[runtime],
        "fixture_sha256": source_digest(files),
        "state": "running",
        "limits": LIMITS,
        "trials": results,
        "total": len(cases),
        "current": None,
    }

    def cancel() -> None:
        if signal.exists():
            raise Cancelled

    def progress(stage: str) -> None:
        report.update(stage=stage, updated=datetime.now(UTC).isoformat())
        save(path, report)
        print(
            run_id,
            f"{len(results)}/{len(cases)}",
            stage,
            report["current"] or "",
            flush=True,
        )

    try:
        progress("building")
        image = build_image(runtime, files, cancel)
        report["image"] = image
        for case in cases:
            cancel()
            report["current"] = case
            progress("preparing")
            result = execute(image, case, cancel=cancel, progress=progress)
            if result["status"] == "timeout":
                raise TimeoutError("Trial deadline exceeded")
            if not result["python"].startswith(runtime + "."):
                raise RuntimeError("Unexpected Python interpreter")
            results.append(result)
            result["comparison"] = comparison(results[0], result)
            progress("checked")
            cancel()
            if budget is not None:
                if case == "baseline" and result["comparison"] != "passed":
                    break
                if case == "regression" and result["comparison"] != "regression":
                    break
        if budget is None:
            report["current"] = None
            progress("timeout_probe")
            probe = execute(image, "baseline", timeout=0.2, cancel=cancel)
            report["timeout_probe"] = probe
            expected = EXPECTED.copy()
            if runtime == "3.13":
                expected["unsupported-python"] = "passed"
            if probe["status"] != "timeout" or any(
                r["status"] != expected[r["case"]] for r in results
            ):
                raise RuntimeError("Unexpected verification outcomes")
        else:
            report["search"] = recommend(results, budget, len(options))
        cancel()
        report.update(state="completed", current=None)
    except (KeyboardInterrupt, Cancelled):
        report["state"] = "cancelled"
    except Exception as exc:
        report.update(state="failed", error=type(exc).__name__)
        raise
    finally:
        progress(report["state"])
        signal.unlink(missing_ok=True)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", choices=BASES, default="3.12")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--budget",
        type=int,
        choices=range(1, 4),
        help="Search instead of running the full matrix",
    )
    group.add_argument("--cancel", metavar="RUN_ID")
    args = parser.parse_args()
    if args.cancel:
        request_cancel(args.cancel)
        print("Cancellation requested")
        return
    report = run(args.python, args.budget)
    if report["state"] == "cancelled":
        raise SystemExit(130)
    if args.budget:
        print(json.dumps(report["search"], indent=2))
    print("Saved", RUNS / (report["id"] + ".json"))


if __name__ == "__main__":
    main()
