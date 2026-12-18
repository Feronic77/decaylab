"""Compare one package's declarations to a target, independent of the host."""

import re
from dataclasses import asdict
from typing import Annotated, Any

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version
from pydantic import BaseModel, ConfigDict, Field

from backend.pypi import Index, index_url

PythonTarget = Annotated[
    str, Field(pattern=r"^3\.(0|[1-9][0-9]?)\.(0|[1-9][0-9]{0,2})$")
]


class RuntimeCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(
        max_length=150, pattern=r"^[a-zA-Z0-9]([a-zA-Z0-9._-]*[a-zA-Z0-9])?$"
    )
    target: PythonTarget
    requirements: list[Annotated[str, Field(max_length=1024)]] = Field(
        min_length=1, max_length=200
    )
    project_python: str | None = Field(default=None, max_length=512)


def declarations(check: RuntimeCheck) -> dict[str, Any]:
    name = canonicalize_name(check.name)
    python = check.target
    env = {"python_version": python.rsplit(".", 1)[0], "python_full_version": python}
    active = []
    specs = []
    conditional = []
    for raw in check.requirements:
        req = Requirement(raw)
        if canonicalize_name(req.name) != name or req.url:
            raise ValueError
        if req.marker:
            # Avoid reading host-dependent marker variables for a hypothetical target.
            expr = re.sub(r'"[^"]*"|\x27[^\x27]*\x27', "", str(req.marker))
            words = set(re.findall(r"[a-zA-Z_]+", expr))
            if words - {
                "python_version",
                "python_full_version",
                "and",
                "or",
                "in",
                "not",
            }:
                conditional.append(raw)
                continue
            if not req.marker.evaluate(environment=env):
                continue
        active.append(raw)
        if req.specifier:
            specs.append(str(req.specifier))
    project_match = (
        SpecifierSet(check.project_python).contains(python)
        if check.project_python
        else None
    )
    return {
        **check.model_dump(),
        "name": name,
        "project_match": project_match,
        "active": active,
        "constraint": ",".join(specs),
        "conditional": conditional,
        "tests": "untested",
        "evidence": "published metadata only",
    }


def compare(context: dict[str, Any], index: Index, cached: bool) -> dict[str, Any]:
    target = Version(context["target"])
    constraints = SpecifierSet(context["constraint"])
    result = {
        **context,
        "source": index_url(context["name"]),
        "retrieved": index.retrieved,
        "cached": cached,
        "skipped_files": index.skipped,
        "latest": str(next(iter(index.releases))) if index.releases else None,
        "candidate": None,
        "excluded": None,
        "unknown": None,
    }
    if context["conditional"]:
        return {
            **result,
            "status": "conditional",
            "reason": "An environment marker needs more than the Python version.",
        }
    if not context["active"]:
        return {
            **result,
            "status": "inactive",
            "reason": "All declarations are inactive for this Python version.",
        }
    for version, files in index.releases.items():
        if not constraints.contains(version):
            continue
        missing = None
        for file in files:
            evidence = {"version": str(version), **asdict(file)}
            try:
                if not file.requires_python:
                    missing = evidence
                    continue
                if SpecifierSet(file.requires_python).contains(target):
                    return {
                        **result,
                        "status": "candidate",
                        "candidate": evidence,
                        "reason": "At least one published file allows this Python version.",
                    }
            except (ValueError, OverflowError):
                missing = evidence
        if missing:
            if not result["unknown"]:
                result["unknown"] = missing
        elif not result["excluded"]:
            result["excluded"] = {
                "version": str(version),
                "requires_python": [f.requires_python for f in files],
            }
    if result["unknown"] or index.skipped or not index.releases:
        return {
            **result,
            "status": "unknown",
            "reason": "No confirmed candidate. Published metadata is missing, invalid or incomplete.",
        }
    if result["excluded"]:
        return {
            **result,
            "status": "blocked",
            "reason": "Every matching stable release excludes this Python version.",
        }
    return {
        **result,
        "status": "no_match",
        "reason": "No non-yanked stable release satisfies the active package constraints.",
    }
