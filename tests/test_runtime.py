import json

import httpx2
import pytest
from fastapi.testclient import TestClient

from backend import pypi
from backend.main import app
from backend.runtime import RuntimeCheck, compare, declarations


def artifact(version, spec=None, **fields):
    return {"filename": f"demo-{version}.tar.gz", "requires-python": spec, **fields}


def payload(files):
    return json.dumps({"name": "demo", "files": files}).encode()


def evaluate(files, requirements=None, project=None):
    check = RuntimeCheck(
        name="Demo",
        target="3.10.1",
        requirements=requirements or ["demo"],
        project_python=project,
    )
    return compare(declarations(check), pypi.parse_index("demo", payload(files)), False)


def test_legacy_egg_does_not_hide_blocked_pin():
    result = evaluate(
        [artifact("2.23", filename="demo-2.23-py2.7.egg"), artifact("2.32.5", ">=3.9")],
        ["demo==2.32.5"],
    )
    assert result["skipped_files"] == 0
    assert result["status"] == "candidate"
    blocked = evaluate(
        [artifact("1", filename="demo-1-py2.7.egg"), artifact("2", ">=3.11")],
        ["demo==2"],
    )
    assert blocked["status"] == "blocked"


def test_highest_stable_matching_release():
    files = [
        artifact("1.9", ">=3"),
        artifact("1.10", ">=3.10.1"),
        artifact("2.0", ">=3.11"),
        artifact("3.0rc1", ">=3"),
        artifact("4", ">=3", yanked=""),
        artifact("5", ">=3", yanked=True),
    ]
    result = evaluate(files, project=">=3.12")
    assert result["candidate"]["version"] == "1.10"
    assert result["latest"] == "2.0"
    assert result["excluded"] == {"version": "2.0", "requires_python": [">=3.11"]}
    assert result["project_match"] is False and result["tests"] == "untested"


def test_independent_file_constraints_and_missing_newer_evidence():
    result = evaluate(
        [
            artifact("3"),
            artifact("2", ">=3.11"),
            artifact("2", ">=3.9", filename="demo-2-py3-none-any.whl"),
        ]
    )
    assert result["candidate"]["filename"].endswith(".whl")
    assert result["unknown"]["version"] == "3" and not result["excluded"]


@pytest.mark.parametrize(
    ("files", "requirements", "expected"),
    [
        ([artifact("1", ">=3.11")], ["demo==1"], "blocked"),
        ([artifact("1", ">=3.11"), artifact("1", None)], ["demo==1"], "unknown"),
        ([artifact("1", "wrong")], ["demo"], "unknown"),
        ([artifact("1", ">=3")], ["demo>=1", "demo<1"], "no_match"),
        ([artifact("1", ">=3")], ['demo;python_version < "3.10"'], "inactive"),
        ([artifact("1", ">=3")], ['demo;sys_platform == "win32"'], "conditional"),
        (
            [artifact("1", ">=3")],
            ['demo;python_full_version == "3.10.1"', 'demo>=2;python_version < "3.10"'],
            "candidate",
        ),
        ([artifact("1", ">=3", filename="other-1.tar.gz")], ["demo"], "unknown"),
        ([], ["demo"], "unknown"),
    ],
)
def test_outcomes(files, requirements, expected):
    assert evaluate(files, requirements)["status"] == expected


@pytest.fixture
def service(monkeypatch, tmp_path):
    calls = []
    replies = []

    def handler(request):
        calls.append(request)
        res = replies.pop(0)
        if isinstance(res, Exception):
            raise res
        return res

    monkeypatch.setattr(pypi, "_cache", pypi.OrderedDict())
    monkeypatch.setattr(
        pypi,
        "index_client",
        lambda: httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
    )
    monkeypatch.setenv("DECAYLAB_DB", str(tmp_path / "db"))
    with TestClient(app) as client:
        yield client, calls, replies


REQUEST = {"name": "Demo", "target": "3.10.1", "requirements": ["demo==1"]}


def test_cache_rechecks_target_and_expiry(service, monkeypatch):
    client, calls, replies = service
    now = 1
    monkeypatch.setattr(pypi, "monotonic", lambda: now)
    replies.extend(
        [
            httpx2.Response(200, content=payload([artifact("1", ">=3.11")]))
            for _ in range(2)
        ]
    )
    first = client.post("/api/runtime", json=REQUEST).json()
    assert not first["cached"] and first["status"] == "blocked"
    second = client.post("/api/runtime", json={**REQUEST, "target": "3.11.0"}).json()
    assert second["cached"] and second["status"] == "candidate"
    assert len(calls) == 1 and str(calls[0].url) == "https://pypi.org/simple/demo/"
    assert "authorization" not in calls[0].headers
    now += 601
    assert not client.post("/api/runtime", json=REQUEST).json()["cached"]
    assert len(calls) == 2 and not client.get("/api/analyses").json()


@pytest.mark.parametrize(
    "invalid",
    [
        {"name": "../other"},
        {"requirements": ["other"]},
        {"requirements": ["demo @ https://example.com"]},
        {"target": "3.11"},
        {"project_python": "bad"},
        {"requirements": []},
    ],
)
def test_invalid_before_network(service, invalid):
    client, calls, _ = service
    assert client.post("/api/runtime", json={**REQUEST, **invalid}).status_code == 422
    assert not calls


@pytest.mark.parametrize(
    ("response", "status"),
    [
        (httpx2.Response(302, headers={"location": "https://example.org"}), 502),
        (httpx2.Response(404), 404),
        (httpx2.Response(429), 429),
        (httpx2.Response(200, content=b"x" * (pypi.MAX_INDEX + 1)), 502),
        (httpx2.Response(200, json={"name": "different", "files": []}), 502),
        (httpx2.Response(200, content=b"not json"), 502),
        (httpx2.ConnectError("secret"), 502),
        (httpx2.ReadTimeout("secret"), 504),
    ],
)
def test_failure_uncached(service, response, status):
    client, calls, replies = service
    replies.append(response)
    result = client.post("/api/runtime", json=REQUEST)
    assert result.status_code == status and "secret" not in result.text
    assert len(calls) == 1 and not pypi._cache
