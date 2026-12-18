"""Run one reviewed pair inside a disposable, offline container."""

import json
import os
import platform
import re
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path
from xml.etree import ElementTree


def run_stage(args: list[str], **kwargs) -> dict:
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, "-m", *args],
        capture_output=True,
        text=True,
        timeout=15,
        **kwargs,
    )
    output = re.sub(r"[^\x09\x0a\x20-\x7e]", "?", proc.stdout + proc.stderr)
    return {
        "exit": proc.returncode,
        "seconds": round(time.monotonic() - start, 4),
        "log": output[-4096:],
    }


def trial(case: str) -> dict:
    if (
        os.getuid() != 10001
        or Path("/var/run/docker.sock").exists()
        or set(os.listdir("/sys/class/net")) != {"lo"}
    ):
        raise RuntimeError("Expected isolated trial environment")
    versions = json.loads(Path("cases.json").read_text())[case]
    pins = dict(zip(("lab-core", "lab-adapter"), versions, strict=True))
    result = {
        "case": case,
        "python": platform.python_version(),
        "pip": version("pip"),
        "pytest": version("pytest"),
        "pins": pins,
        "tests": None,
        "status": "install_failed",
    }
    install = run_stage(
        [
            "pip",
            "--isolated",
            "--disable-pip-version-check",
            "install",
            "--no-index",
            "--no-cache-dir",
            "--only-binary=:all:",
            "--find-links=/lab/wheels",
            "--target=/tmp/site",
            "--report=/tmp/installed.json",
            *[f"{k}=={v}" for k, v in pins.items()],
        ]
    )
    result["install"] = install
    if install["exit"]:
        return result
    installed = json.loads(Path("/tmp/installed.json").read_text())["install"]
    result["artifacts"] = [
        {
            "name": item["metadata"]["name"],
            "version": item["metadata"]["version"],
            "sha256": item["download_info"]["archive_info"]["hashes"]["sha256"],
        }
        for item in installed
    ]
    suite = "empty" if case == "no-tests" else "contract"
    tests = run_stage(
        [
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "--junitxml=/tmp/result.xml",
            f"fixtures/{suite}.py",
        ],
        env={**os.environ, "PYTHONPATH": "/tmp/site"},
    )
    result["tests"] = tests
    result["status"] = "test_error"
    if not Path("/tmp/result.xml").exists():
        return result
    cases = ElementTree.parse("/tmp/result.xml").findall(".//testcase")
    counts = {key: 0 for key in ("passed", "failed", "skipped", "errors")}
    for node in cases:
        outcome = next(
            (
                value
                for tag, value in [
                    ("error", "errors"),
                    ("failure", "failed"),
                    ("skipped", "skipped"),
                ]
                if node.find(tag) is not None
            ),
            "passed",
        )
        counts[outcome] += 1
    tests["counts"] = counts
    tests["collected"] = sorted(node.attrib["name"] for node in cases)
    if tests["exit"] == 5 or (tests["exit"] == 0 and not counts["passed"]):
        result["status"] = "untested"
    elif tests["exit"] == 1 and counts["failed"]:
        result["status"] = "test_failed"
    elif (
        tests["exit"] == 0
        and counts["passed"]
        and not counts["errors"]
        and not counts["failed"]
    ):
        result["status"] = "passed"
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(trial(sys.argv[1])))
    except subprocess.TimeoutExpired:
        print(json.dumps({"case": sys.argv[1], "status": "timeout", "tests": None}))
