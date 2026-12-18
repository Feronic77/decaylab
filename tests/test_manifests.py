from hashlib import sha256

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.manifests import MAX_BYTES, ManifestError, inspect_manifest

REQ = "requirements.txt"
TOML = "pyproject.toml"


def test_group_conditional_declarations():
    body = b"\xef\xbb\xbf# private\r\nA_b[extra]>=2 ; python_version < '3.11' # old\r\na.b\r\n"
    data = inspect_manifest(REQ, body)
    assert data["sha256"] == sha256(body).hexdigest()
    assert data["transitive"] is None and data["tests"] == "untested"
    assert data["packages"] == [
        {
            "id": "a-b",
            "resolved_version": None,
            "declarations": [
                {
                    "position": 2,
                    "constraint": ">=2",
                    "extras": ["extra"],
                    "marker": 'python_version < "3.11"',
                },
                {"position": 3, "constraint": None, "extras": [], "marker": None},
            ],
        }
    ]


def test_static_toml():
    data = inspect_manifest(
        TOML,
        b'[project]\nrequires-python=">=3.10"\ndependencies=["Foo==2"]\n[project.optional-dependencies]\ndev=["pytest"]',
    )
    assert data["requires_python"] == ">=3.10"
    assert len(data["packages"]) == 1
    assert data["packages"][0]["declarations"][0]["constraint"] == "==2"


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        ("../requirements.txt", b"foo"),
        ("setup.py", b"foo"),
        (REQ, b"\xff"),
        (REQ, b"\x00"),
        (REQ, b"# comment"),
        (REQ, b"-r private"),
        (REQ, b"--extra-index-url https://private"),
        (REQ, b"pkg @ https://private"),
        (REQ, b"../private"),
        (REQ, b"-e ."),
        (REQ, b"foo\\"),
        (REQ, b"bad requirement"),
        (REQ, b"a" * 513),
        (REQ, b"a\n" * 201),
        (REQ, b"#" * (MAX_BYTES + 1)),
        (TOML, b"[project"),
        (TOML, b"project=false"),
        (TOML, b'[project]\ndynamic=["dependencies"]'),
        (TOML, b"[project]\ndependencies=[false]"),
        (TOML, b'[project]\ndependencies=["a"]\nrequires-python="invalid"'),
        (TOML, b"[project]\ndependencies=" + b"[" * 1000 + b"]" * 1000),
    ],
)
def test_reject_invalid_manifest(filename, content):
    with pytest.raises(ManifestError) as exc:
        inspect_manifest(filename, content)
    assert "private" not in str(exc.value)


def test_limits_inclusive():
    assert (
        len(inspect_manifest(REQ, b"a\n" * 200)["packages"][0]["declarations"]) == 200
    )
    assert (
        inspect_manifest(REQ, b"a\n" + b"#" * (MAX_BYTES - 2))["packages"][0]["id"]
        == "a"
    )


def test_api_keeps_inputs_ephemeral(tmp_path, monkeypatch):
    monkeypatch.setenv("DECAYLAB_DB", str(tmp_path / "history.db"))
    with TestClient(app) as client:
        path = "/api/manifests/requirements.txt"
        headers = {"Content-Type": "text/plain;charset=utf-8"}
        result = client.post(path, content=b"foo # private", headers=headers)
        assert result.status_code == 200 and "private" not in result.text
        assert result.headers["cache-control"] == "no-store"
        assert client.post(path, json={"path": "private"}).status_code == 415
        assert (
            client.post(
                path, content=iter([b"a" * MAX_BYTES, b"a"]), headers=headers
            ).status_code
            == 413
        )
        error = client.post(path, content=b"foo\n-r private", headers=headers)
        assert (
            error.status_code == 422
            and "private" not in error.text
            and "Line 2" in error.text
        )
        assert not client.get("/api/analyses").json()
