"""Read reviewed manifests and replay dependency edges from pip metadata."""

import json
import tomllib
from hashlib import sha256
from pathlib import Path
from typing import Any

import networkx as nx
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = {"weather-cli": "requirements.txt", "markdown-viewer": "pyproject.toml"}


def manifest_entries(filename: str, content: str) -> tuple[list[str], str | None]:
    if filename == "requirements.txt":
        lines = [line.partition("#")[0].strip() for line in content.splitlines()]
        return [line for line in lines if line], None
    if filename != "pyproject.toml":
        raise ValueError("Unsupported manifest")
    project = tomllib.loads(content).get("project", {})
    deps = project.get("dependencies")
    if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
        raise ValueError("Expected static project.dependencies")
    return deps, project.get("requires-python")


def analyze(name: str) -> dict[str, Any]:
    filename = SAMPLES[name]
    folder = ROOT / "samples" / name
    content = (folder / filename).read_text(encoding="utf8")
    snapshot = json.loads((folder / "resolution.json").read_bytes())
    if sha256(content.encode()).hexdigest() != snapshot["manifest_sha256"]:
        raise ValueError("Manifest changed since resolution")
    return build_graph(name, filename, content, snapshot)


def build_graph(
    name: str, filename: str, content: str, snapshot: dict[str, Any]
) -> dict[str, Any]:
    entries, runtime = manifest_entries(filename, content)
    env = snapshot["environment"]
    python = env["python_full_version"]
    packages = {canonicalize_name(p["name"]): p for p in snapshot["packages"]}
    graph: nx.DiGraph[str] = nx.DiGraph()
    graph.add_node(name)
    edges = []
    for parent, requirements in [
        (name, entries),
        *((k, p["requires_dist"] or []) for k, p in packages.items()),
    ]:
        for raw in requirements:
            req = Requirement(raw)
            if req.marker and not req.marker.evaluate({**env, "extra": ""}):
                continue
            child = canonicalize_name(req.name)
            if req.url or req.extras or child not in packages:
                raise ValueError("Unsupported requirement or incomplete snapshot")
            graph.add_edge(parent, child)
            edges.append(
                {
                    "source": parent,
                    "target": child,
                    "requirement": raw,
                    "matches": req.specifier.contains(
                        packages[child]["version"], prereleases=True
                    ),
                }
            )
    paths = nx.single_source_shortest_path(graph, name)
    if set(paths) != {name, *packages}:
        raise ValueError("Unreachable package in snapshot")
    cycles = [
        sorted(group)
        for group in nx.strongly_connected_components(graph)
        if len(group) > 1 or any(graph.has_edge(n, n) for n in group)
    ]
    nodes = []
    for key, p in packages.items():
        spec = p["requires_python"]
        nodes.append(
            {
                **p,
                "id": key,
                "direct": graph.has_edge(name, key),
                "path": paths[key],
                "runtime_match": SpecifierSet(spec).contains(python) if spec else None,
                "dependents": sorted(nx.ancestors(graph, key) - {name}),
            }
        )
    return {
        "sample": name,
        "manifest": filename,
        "content": content,
        "requires_python": runtime,
        "runtime_match": SpecifierSet(runtime).contains(python) if runtime else None,
        "evidence": "pip dry run",
        "tests": "untested",
        "provenance": {k: v for k, v in snapshot.items() if k != "packages"},
        "nodes": nodes,
        "edges": edges,
        "cycles": cycles,
    }
