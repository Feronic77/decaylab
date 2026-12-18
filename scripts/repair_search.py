"""Cardinality-first search over a finite set of reviewed upgrade pairs."""

from collections.abc import Iterator
from itertools import combinations, product
from typing import Any

from packaging.specifiers import SpecifierSet
from packaging.version import Version

PACKAGES = ("lab-core", "lab-adapter")
BOUNDS = (">=2,<3", ">=1,<3")


def configurations(
    start: tuple[str, ...], options: list[list[str]]
) -> Iterator[tuple[str, ...]]:
    """Generate one layer at a time, never constructing the full product."""
    for size in range(1, len(start) + 1):
        for changed in combinations(range(len(start)), size):
            for values in product(*(options[i] for i in changed)):
                candidate = list(start)
                for i, value in zip(changed, values, strict=True):
                    candidate[i] = value
                yield tuple(candidate)


def candidates(catalog: dict[str, list[str]]) -> list[str]:
    start = tuple(catalog["regression"])
    names = {tuple(pins): case for case, pins in catalog.items() if case != "no-tests"}
    options = []
    for i, bound in enumerate(BOUNDS):
        spec = SpecifierSet(bound)
        versions = {
            pins[i]
            for pins in names
            if spec.contains(pins[i]) and Version(pins[i]) > Version(start[i])
        }
        options.append(sorted(versions, key=Version))
    return [names[pair] for pair in configurations(start, options) if pair in names]


def recommend(
    runs: list[dict[str, Any]], budget: int, available: int
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "bounds": dict(zip(PACKAGES, BOUNDS, strict=True)),
        "budget": budget,
        "available": available,
        "tested": max(0, len(runs) - 2),
        "repairs": [],
        "status": "inconclusive",
    }
    if (
        len(runs) < 2
        or runs[0]["comparison"] != "passed"
        or runs[1]["comparison"] != "regression"
    ):
        return result
    origin = runs[1]["pins"]
    best = len(PACKAGES) + 1
    for run in runs[2:]:
        if run["comparison"] != "passed":
            continue
        changes = [
            {"package": k, "before": origin[k], "after": run["pins"][k]}
            for k in PACKAGES
            if run["pins"][k] != origin[k]
        ]
        if not changes or len(changes) > best:
            continue
        if len(changes) < best:
            result["repairs"] = []
            best = len(changes)
        result["repairs"].append({"case": run["case"], "changes": changes})
    result["status"] = "found" if result["repairs"] else "none_found"
    return result
