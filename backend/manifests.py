"""Bounded static analysis of untrusted, in-memory Python declarations."""

import re
import tomllib
from hashlib import sha256
from typing import Any

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name

MAX_BYTES = 65536
MAX_ENTRIES = 200
MAX_LENGTH = 512


class ManifestError(ValueError):
    """A safe diagnostic that does not quote uploaded content."""


def project_entries(text: str) -> tuple[list[tuple[int, str]], str | None]:
    try:
        project = tomllib.loads(text).get("project")
    except (ValueError, RecursionError, OverflowError) as exc:
        raise ManifestError(
            "Invalid or overly nested TOML. Check the file syntax."
        ) from exc
    if not isinstance(project, dict):
        raise ManifestError("Expected a [project] table with static dependencies.")
    dynamic = project.get("dynamic", [])
    if not isinstance(dynamic, list) or any(
        k in dynamic for k in ("dependencies", "requires-python")
    ):
        raise ManifestError(
            "Dynamic dependencies or Python requirements are unsupported."
        )
    deps = project.get("dependencies")
    if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
        raise ManifestError("Expected project.dependencies as an array of strings.")
    runtime = project.get("requires-python")
    if runtime is not None:
        if (
            not isinstance(runtime, str)
            or not runtime.strip()
            or len(runtime) > MAX_LENGTH
        ):
            raise ManifestError("Invalid project.requires-python constraint.")
        try:
            SpecifierSet(runtime)
        except ValueError as exc:
            raise ManifestError("Invalid project.requires-python constraint.") from exc
    return list(enumerate(deps, 1)), runtime


def inspect_manifest(filename: str, body: bytes) -> dict[str, Any]:
    if len(body) > MAX_BYTES:
        raise ManifestError("File exceeds 64 KiB.")
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ManifestError("Use a UTF-8 encoded file.") from exc
    if "\x00" in text:
        raise ManifestError("Binary files are unsupported.")
    runtime = None
    if filename == "requirements.txt":
        entries = []
        for index, line in enumerate(text.splitlines(), 1):
            line = re.split(r"(?<=\s)#", line.strip(), maxsplit=1)[0].strip()
            if line and not line.startswith("#"):
                entries.append((index, line))
        unit = "Line"
    elif filename == "pyproject.toml":
        entries, runtime = project_entries(text)
        unit = "Dependency"
    else:
        raise ManifestError("Choose requirements.txt or pyproject.toml.")
    if len(entries) > MAX_ENTRIES:
        raise ManifestError("Maximum 200 dependency declarations per file.")
    if not entries:
        raise ManifestError("No direct dependencies declared in this file.")
    packages: dict[str, list[dict[str, Any]]] = {}
    for index, raw in entries:
        location = f"{unit} {index}"
        if len(raw) > MAX_LENGTH:
            raise ManifestError(f"{location} exceeds 512 characters.")
        if (
            raw.lstrip().startswith("-")
            or raw.endswith("\\")
            or "@" in raw
            or "://" in raw
        ):
            raise ManifestError(
                f"{location}: options, includes, continuations and URLs are unsupported."
            )
        try:
            req = Requirement(raw)
            if req.url:
                raise ValueError
            record = {
                "position": index,
                "constraint": str(req.specifier) or None,
                "marker": str(req.marker) if req.marker else None,
                "extras": sorted(req.extras),
            }
        except (ValueError, RecursionError, OverflowError) as exc:
            raise ManifestError(
                f"{location}: expected a named Python package requirement."
            ) from exc
        packages.setdefault(canonicalize_name(req.name), []).append(record)
    return {
        "manifest": filename,
        "sha256": sha256(body).hexdigest(),
        "requires_python": runtime,
        "evidence": "declared only",
        "tests": "untested",
        "transitive": None,
        "packages": [
            {"id": key, "declarations": items, "resolved_version": None}
            for key, items in packages.items()
        ],
    }
