"""Read published local CLI snapshots. This module has no execution path."""

import json
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Evidence(BaseModel):
    model_config = ConfigDict(strict=True, allow_inf_nan=False)


class Step(Evidence):
    exit: int
    seconds: float
    log: str


class Suite(Step):
    counts: dict[str, int]


class Trial(Evidence):
    case: str
    comparison: str
    python: str
    pip: str
    pytest: str
    pins: dict[str, str]
    elapsed: float
    install: Step
    tests: Suite | None


class Change(Evidence):
    package: str
    before: str
    after: str


class Repair(Evidence):
    case: str
    changes: list[Change]


class Search(Evidence):
    tested: int
    available: int
    budget: int
    status: Literal["found", "none_found", "inconclusive"]
    repairs: list[Repair]


class Snapshot(Evidence):
    id: str
    runtime: Literal["3.12", "3.13"]
    mode: Literal["matrix", "search"]
    state: Literal["running", "completed", "failed", "cancelled"]
    stage: str
    recorded: str
    updated: str
    total: int = Field(ge=1, le=9)
    fixture_sha256: str
    image: str | None = None
    current: str | None = None
    error: str | None = None
    trials: list[Trial]
    search: Search | None = None


def directory() -> Path:
    return Path(os.getenv("DECAYLAB_TRIAL_RUNS", ".local/trial-runs"))


def read(run_id: str) -> dict[str, Any] | None:
    return _read(directory(), run_id)


def _read(folder: Path, run_id: str) -> dict[str, Any] | None:
    if not re.fullmatch("[a-f0-9]{32}", run_id):
        return None
    path = folder / f"{run_id}.json"
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 512 * 1024:
            return None
        record = json.loads(path.read_bytes())
        snapshot = Snapshot.model_validate(record)
        if snapshot.id != run_id or len(snapshot.trials) > snapshot.total:
            return None
        # Preserve additional provenance and logs verbatim for JSON export.
        assert isinstance(record, dict)
        return record
    except (OSError, ValueError, RecursionError):
        return None


@lru_cache(maxsize=1024)
def _summary(folder: Path, run_id: str, fingerprint: tuple[int, ...]) -> dict[str, Any]:
    # The CLI replaces each report atomically. Only keep validated summary fields.
    run = _read(folder, run_id)
    if run is None:
        raise ValueError("Snapshot unavailable")
    return {key: run[key] for key in ("id", "runtime", "mode", "state", "recorded")}


def recent() -> list[dict[str, Any]]:
    folder = directory().resolve()
    records = []
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                if not re.fullmatch(r"[a-f0-9]{32}\.json", entry.name):
                    continue
                try:
                    if not entry.is_file(follow_symlinks=False):
                        continue
                    info = entry.stat(follow_symlinks=False)
                    fingerprint = (
                        info.st_ino,
                        info.st_ctime_ns,
                        info.st_mtime_ns,
                        info.st_size,
                    )
                    records.append(
                        _summary(folder, entry.name[:-5], fingerprint).copy()
                    )
                except (ValueError, OSError):
                    continue
    except FileNotFoundError:
        return []
    return sorted(records, key=lambda item: item["recorded"], reverse=True)[:50]
