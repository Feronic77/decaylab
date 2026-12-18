import httpx2
import pytest
from fastapi.testclient import TestClient

from backend import github
from backend.main import app

URL = "https://github.com/example/project"
SHA = "a" * 40
HEAD = [{"sha": SHA}]


@pytest.fixture
def service(tmp_path, monkeypatch):
    monkeypatch.setenv("DECAYLAB_DB", str(tmp_path / "history.db"))
    monkeypatch.setattr(github, "_cache", github.OrderedDict())
    calls = []
    replies = []

    def handle(request):
        calls.append(request)
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(
        github,
        "github_client",
        lambda: httpx2.AsyncClient(
            base_url="https://api.github.com", transport=httpx2.MockTransport(handle)
        ),
    )
    with TestClient(app) as client:
        yield client, calls, replies


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/a/b",
        "https://github.com.evil.test/a/b",
        "https://github.com@other.test/a/b",
        "https://github.com/a/b/tree/main",
        "https://github.com/a/b?ref=foo",
        "https://github.com/a/b#private",
        "https://github.com/a/..",
        "https://github.com/a/%2e",
        "https://github.com/a/b\\file",
        "https://user:private@github.com/a/b",
        "https://github.com:443/a/b",
    ],
)
def test_reject_before_network(service, url):
    client, calls, _ = service
    response = client.post("/api/github", json={"url": url})
    assert response.status_code == 422 and not calls
    assert "private" not in response.text


def test_pinned_files_cache_and_changed_commit(service):
    client, calls, replies = service
    replies.extend(
        [
            httpx2.Response(200, json=HEAD),
            httpx2.Response(200, content=b'[project]\ndependencies=["click"]'),
            httpx2.Response(200, content=b"foo==2"),
            httpx2.Response(200, json=HEAD),
            httpx2.Response(200, json=[{"sha": "b" * 40}]),
            httpx2.Response(404),
            httpx2.Response(200, content=b"bar"),
        ]
    )

    def fetch():
        return client.post("/api/github", json={"url": URL + ".git/"})

    first = fetch().json()
    assert first["repository"] == "example/project" and first["commit"] == SHA
    assert not first["cached"] and len(first["manifests"]) == 2
    assert first["manifests"][1]["packages"][0]["id"] == "foo"
    for req, filename in zip(calls[1:], github.ROOT_FILES, strict=True):
        assert (
            str(req.url)
            == f"https://api.github.com/repos/example/project/contents/{filename}?ref={SHA}"
        )
        assert "authorization" not in req.headers
    assert fetch().json() == {**first, "cached": True}
    assert len(calls) == 4
    changed = fetch().json()
    assert changed["commit"] == "b" * 40 and not changed["cached"]
    assert changed["manifests"][0]["packages"][0]["id"] == "bar"
    assert not client.get("/api/analyses").json()


@pytest.mark.parametrize(
    "problem,expected",
    [
        (httpx2.Response(404), 404),
        (httpx2.Response(409), 422),
        (httpx2.Response(403), 429),
        (httpx2.Response(429), 429),
        (httpx2.Response(500), 502),
        (httpx2.Response(301, headers={"location": "https://other.test"}), 422),
        (httpx2.Response(200, json=[{"sha": "private"}]), 502),
        (httpx2.Response(200, content=b"x" * 262145), 502),
        (httpx2.ConnectError("private"), 502),
        (httpx2.ReadTimeout("private"), 504),
    ],
)
def test_upstream_errors(service, problem, expected):
    client, calls, replies = service
    replies.append(problem)
    response = client.post("/api/github", json={"url": URL})
    assert response.status_code == expected and "private" not in response.text
    assert len(calls) == 1 and not github._cache


@pytest.mark.parametrize("content", [b"private", b"x" * 65537])
def test_partial_success_and_expiration(service, content, monkeypatch):
    client, calls, replies = service
    monkeypatch.setattr(github, "CACHE_SECONDS", 0)
    for _ in range(2):
        replies.extend(
            [
                httpx2.Response(200, json=HEAD),
                httpx2.Response(200, content=content),
                httpx2.Response(200, content=b"foo"),
            ]
        )
        response = client.post("/api/github", json={"url": URL})
        assert response.status_code == 200 and "private" not in response.text
        assert "pyproject.toml" in response.json()["skipped"]
        assert not response.json()["cached"]
    assert len(calls) == 6


def test_no_manifests(service):
    client, _, replies = service
    replies.extend(
        [httpx2.Response(200, json=HEAD), httpx2.Response(404), httpx2.Response(404)]
    )
    response = client.post("/api/github", json={"url": URL})
    assert response.status_code == 422 and "root" in response.text
