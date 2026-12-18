"""Offline ASGI measurements against temporary history and synthetic declarations."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from math import ceil
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import Any
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.analysis import ROOT
from backend.main import app


def seed(folder: Path, count: int) -> None:
    demo = json.loads((ROOT / "frontend/src/label-trials.json").read_bytes())
    for i in range(count):
        key = f"{i:032x}"
        record = dict(
            demo,
            id=key,
            mode="matrix",
            runtime="3.12",
            stage="completed",
            state="completed",
            total=9,
            recorded=f"2026-01-01T00:{i // 60:02}:{i % 60:02}+00:00",
            updated="2026-01-01T01:00:00+00:00",
        )
        (folder / f"{key}.json").write_bytes(json.dumps(record).encode())


def measure(client: TestClient) -> None:
    body = "\n".join(f"sample-{i}>=1.0,<3; python_version >= '3.9'" for i in range(200))
    calls: list[tuple[str, str, dict[str, Any]]] = [
        ("GET", "/api/samples/weather-cli", {}),
        (
            "POST",
            "/api/manifests/requirements.txt",
            {"content": body, "headers": {"content-type": "text/plain"}},
        ),
        (
            "POST",
            "/api/runtime/report",
            {"json": {"sample": "weather-cli", "target": "3.9.0"}},
        ),
        ("POST", "/api/analyses", {"json": {"sample": "markdown-viewer"}}),
        ("GET", "/api/analyses", {}),
        ("GET", "/api/trials", {}),
    ]

    def timed(index: int) -> float:
        method, path, kwargs = calls[index]
        start = perf_counter()
        response = client.request(method, path, **kwargs)
        elapsed = (perf_counter() - start) * 1000
        response.raise_for_status()
        data = response.json()
        if index == 1 and len(data["packages"]) != 200:
            raise ValueError("Incomplete manifest")
        if index in (4, 5) and len(data) != 50:
            raise ValueError("Incomplete history")
        return elapsed

    for _ in range(50):
        timed(3)

    def display(label: str, results: list[float]) -> None:
        print(
            f"{label:36} {len(results):3} requests  median {median(results):6.2f} ms  p95 {sorted(results)[ceil(len(results) * 0.95) - 1]:6.2f} ms"
        )

    for index, (method, path, _) in enumerate(calls):
        timed(index)
        display(f"{method} {path}", [timed(index) for _ in range(30)])
    with ThreadPoolExecutor(max_workers=4) as pool:
        display("Mixed, 4 workers", list(pool.map(timed, list(range(len(calls))) * 20)))


if __name__ == "__main__":
    with (
        TemporaryDirectory() as tmp,
        patch.dict(
            os.environ,
            DECAYLAB_DB=str(Path(tmp) / "qa.sqlite"),
            DECAYLAB_TRIAL_RUNS=tmp,
        ),
    ):
        seed(Path(tmp), 250)
        with TestClient(app) as client:
            measure(client)
