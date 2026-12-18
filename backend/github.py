"""Anonymous, read-only GitHub REST import. No clone or package resolution."""

import asyncio
import json
import re
from collections import OrderedDict
from datetime import UTC, datetime
from time import monotonic
from typing import Any

import httpx2
from starlette.concurrency import run_in_threadpool

from backend.manifests import MAX_BYTES, ManifestError, inspect_manifest

ROOT_FILES = ("pyproject.toml", "requirements.txt")
CACHE_SECONDS = 600
CACHE_SIZE = 16
_cache: OrderedDict[tuple[str, str], tuple[float, dict[str, Any]]] = OrderedDict()


class ImportFailure(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        super().__init__(message)


def repository_name(url: str) -> str:
    match = re.fullmatch(
        r"https://github\.com/([a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?)/([a-z0-9_.-]{1,104})/?",
        url,
        flags=re.ASCII | re.I,
    )
    if match:
        owner, name = match.groups()
        name = name.removesuffix(".git")
        if name.strip(".") and len(name) <= 100:
            return f"{owner}/{name}"
    raise ImportFailure(
        422, "Enter a public repository URL like https://github.com/pallets/flask."
    )


def github_client() -> httpx2.AsyncClient:
    return httpx2.AsyncClient(
        base_url="https://api.github.com",
        timeout=6,
        trust_env=False,
        follow_redirects=False,
        headers={"User-Agent": "DecayLab", "Accept-Encoding": "identity"},
    )


async def download(
    client: httpx2.AsyncClient, path: str, *, manifest: bool = False
) -> bytes | None:
    accept = (
        "application/vnd.github.raw+json" if manifest else "application/vnd.github+json"
    )
    async with client.stream("GET", path, headers={"Accept": accept}) as response:
        status = response.status_code
        if status == 404 and manifest:
            return None
        if status in (401, 404):
            raise ImportFailure(
                404, "Repository unavailable. Check the URL and public visibility."
            )
        if status == 409:
            raise ImportFailure(
                422,
                "GitHub could not find a readable commit. The repository may be empty.",
            )
        if status in (403, 429):
            raise ImportFailure(
                429,
                "GitHub denied this request or limited anonymous access. Try again later.",
            )
        if 300 <= status < 400:
            raise ImportFailure(
                422, "GitHub redirected the request. Use the current repository URL."
            )
        if (
            status != 200
            or response.headers.get("content-encoding", "identity") != "identity"
        ):
            raise ImportFailure(
                502, "GitHub returned an unexpected response. Try again later."
            )
        body = bytearray()
        async for chunk in response.aiter_bytes():
            if len(body) + len(chunk) > (MAX_BYTES if manifest else 262144):
                if manifest:
                    raise ManifestError("File exceeds 64 KiB.")
                raise ImportFailure(502, "Commit metadata exceeds the response limit.")
            body.extend(chunk)
        return bytes(body)


async def head(client: httpx2.AsyncClient, repo: str) -> str:
    raw = await download(client, f"/repos/{repo}/commits?per_page=1")
    try:
        sha = json.loads(raw or b"")[0]["sha"]
        if isinstance(sha, str) and re.fullmatch("[0-9a-f]{40}", sha):
            return sha
    except (ValueError, KeyError, TypeError, IndexError, RecursionError):
        pass
    raise ImportFailure(502, "GitHub returned invalid commit metadata.")


async def snapshot(client: httpx2.AsyncClient, repo: str) -> dict[str, Any]:
    commit = await head(client, repo)
    key = (repo, commit)
    now = monotonic()
    for old_key, (expiry, _) in list(_cache.items()):
        if expiry <= now:
            del _cache[old_key]
    if key in _cache:
        _cache.move_to_end(key)
        return {**_cache[key][1], "cached": True}
    manifests = []
    skipped = {}
    for filename in ROOT_FILES:
        try:
            raw = await download(
                client, f"/repos/{repo}/contents/{filename}?ref={commit}", manifest=True
            )
            if raw is not None:
                manifests.append(
                    await run_in_threadpool(inspect_manifest, filename, raw)
                )
        except ManifestError as exc:
            skipped[filename] = str(exc)
    if not manifests:
        details = " ".join(f"{name}: {reason}" for name, reason in skipped.items())
        raise ImportFailure(
            422,
            details
            or "No pyproject.toml or requirements.txt found at the repository root.",
        )
    result = {
        "repository": repo,
        "commit": commit,
        "retrieved": datetime.now(UTC).isoformat(),
        "manifests": manifests,
        "skipped": skipped,
    }
    _cache[key] = (monotonic() + CACHE_SECONDS, result)
    if len(_cache) > CACHE_SIZE:
        _cache.popitem(last=False)
    return {**result, "cached": False}


async def inspect_repository(url: str) -> dict[str, Any]:
    repo = repository_name(url)
    try:
        async with asyncio.timeout(18), github_client() as client:
            return await snapshot(client, repo)
    except (TimeoutError, httpx2.TimeoutException) as exc:
        raise ImportFailure(504, "GitHub timed out. Try again.") from exc
    except httpx2.HTTPError as exc:
        raise ImportFailure(
            502, "Could not reach GitHub. Check the connection and retry."
        ) from exc
