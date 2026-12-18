"""Evaluate only the versions in a controlled pip snapshot, without resolution."""

from collections import deque
from typing import Any

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name

from backend.analysis import manifest_entries


def evaluate(snapshot: dict[str, Any], python: str) -> dict[str, Any]:
    root = snapshot["sample"]
    entries, bounds = manifest_entries(snapshot["manifest"], snapshot["content"])
    env = {
        **snapshot["provenance"]["environment"],
        "python_full_version": python,
        "python_version": python.rsplit(".", 1)[0],
        "extra": "",
    }
    if env["implementation_name"] == "cpython":
        env["implementation_version"] = python
    nodes = {n["id"]: n for n in snapshot["nodes"]}
    paths = {root: [root]}
    incoming: dict[str, list[dict[str, Any]]] = {}
    inactive = []
    queue = deque([root])
    while queue:
        parent = queue.popleft()
        requirements = (
            entries if parent == root else nodes[parent]["requires_dist"] or []
        )
        for raw in requirements:
            req = Requirement(raw)
            child = canonicalize_name(req.name)
            edge = {"source": parent, "target": child, "requirement": raw}
            if req.marker and not req.marker.evaluate(environment=env):
                inactive.append(edge)
                continue
            node = nodes.get(child)
            matches = None
            if node and not req.url:
                matches = req.specifier.contains(node["version"], prereleases=True)
            incoming.setdefault(child, []).append(
                {**edge, "matches": matches, "unsupported": bool(req.url or req.extras)}
            )
            if child not in paths:
                paths[child] = [*paths[parent], child]
                if node:
                    queue.append(child)
    rows = {}
    for key in dict.fromkeys([*nodes, *incoming]):
        package = nodes.get(key, {})
        version = package.get("version")
        spec = package.get("requires_python")
        edges = incoming.get(key, [])
        issues = []
        if edges:
            if any(e["matches"] is False for e in edges):
                issues.append("version_conflict")
            if not version:
                issues.append("missing_package")
            elif not spec:
                issues.append("missing_bound")
            elif not SpecifierSet(spec).contains(python):
                issues.append("python_excluded")
            if any(e["unsupported"] for e in edges):
                issues.append("unsupported_requirement")
        if not edges:
            status = "inactive"
        elif "version_conflict" in issues or "python_excluded" in issues:
            status = "blocked"
        elif issues:
            status = "unknown"
        else:
            status = "match"
        rows[key] = {
            "id": key,
            "version": version,
            "requires_python": spec,
            "status": status,
            "issues": issues,
            "path": paths.get(key),
            "incoming": edges,
        }
    project_match = SpecifierSet(bounds).contains(python) if bounds else None
    return {
        "python": python,
        "project_match": project_match,
        "packages": rows,
        "inactive_requirements": inactive,
    }


def repository_report(snapshot: dict[str, Any], target: str) -> dict[str, Any]:
    provenance = snapshot["provenance"]
    recorded = evaluate(snapshot, provenance["environment"]["python_full_version"])
    proposed = evaluate(snapshot, target)
    counts = {state: 0 for state in ("blocked", "unknown", "match", "inactive")}
    for row in proposed["packages"].values():
        counts[row["status"]] += 1
    if counts["blocked"] or proposed["project_match"] is False:
        verdict = "blocked"
    elif counts["unknown"] or proposed["project_match"] is None:
        verdict = "incomplete"
    else:
        verdict = "no_exclusions"
    return {
        "sample": snapshot["sample"],
        "analysis_id": snapshot.get("id"),
        "manifest": snapshot["manifest"],
        "requires_python": snapshot["requires_python"],
        "provenance": provenance,
        "evidence": "fixed-version metadata comparison",
        "tests": "untested",
        "verdict": verdict,
        "counts": counts,
        "recorded": recorded,
        "target": proposed,
    }
