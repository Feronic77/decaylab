"""Read public file metadata without downloading distributions or running pip."""

import asyncio
import json
from collections import OrderedDict
from dataclasses import dataclass
from datetime import UTC, datetime
from time import monotonic

import httpx2
from packaging.utils import (
    canonicalize_name,
    parse_sdist_filename,
    parse_wheel_filename,
)
from packaging.version import Version
from starlette.concurrency import run_in_threadpool

MAX_INDEX = 4 * 1024 * 1024
CACHE_SECONDS = 600
CACHE_SIZE = 16


class IndexErrorResponse(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        super().__init__(message)


@dataclass(frozen=True)
class File:
    filename: str
    requires_python: str | None
    uploaded: str | None


@dataclass(frozen=True)
class Index:
    releases: dict[Version, list[File]]
    retrieved: str
    skipped: int


_cache: OrderedDict[str, tuple[float, Index]] = OrderedDict()


def parse_index(name: str, raw: bytes) -> Index:
    try:
        data = json.loads(raw)
        if (
            not isinstance(data, dict)
            or not isinstance(data.get("name"), str)
            or canonicalize_name(data["name"]) != name
            or not isinstance(data.get("files"), list)
        ):
            raise ValueError
        groups: dict[Version, dict[str | None, File]] = {}
        skipped = 0
        for row in data["files"]:
            if not isinstance(row, dict) or not isinstance(row.get("filename"), str):
                raise ValueError
            if row.get("yanked", False) is not False:
                continue
            filename = row["filename"]
            # Legacy distributions (for example .egg) are outside this check.
            if not filename.endswith((".whl", ".tar.gz", ".zip")):
                continue
            try:
                if len(filename) > 512:
                    raise ValueError
                if filename.endswith(".whl"):
                    package, version, _, _ = parse_wheel_filename(filename)
                else:
                    package, version = parse_sdist_filename(filename)
                if package != name:
                    raise ValueError
            except (ValueError, OverflowError):
                skipped += 1
                continue
            if version.is_prerelease or version.local:
                continue
            spec = row.get("requires-python")
            if not isinstance(spec, str) or not spec.strip() or len(spec) > 512:
                spec = None
            uploaded = row.get("upload-time")
            file = File(filename, spec, uploaded if isinstance(uploaded, str) else None)
            groups.setdefault(version, {}).setdefault(spec, file)
        return Index(
            {v: list(groups[v].values()) for v in sorted(groups, reverse=True)},
            datetime.now(UTC).isoformat(),
            skipped,
        )
    except (ValueError, RecursionError, OverflowError) as exc:
        raise IndexErrorResponse(
            502, "PyPI returned invalid package metadata."
        ) from exc


def index_url(name: str) -> str:
    return f"https://pypi.org/simple/{name}/"


def index_client() -> httpx2.AsyncClient:
    return httpx2.AsyncClient(
        trust_env=False,
        follow_redirects=False,
        timeout=6,
        headers={
            "Accept": "application/vnd.pypi.simple.v1+json",
            "Accept-Encoding": "identity",
            "User-Agent": "DecayLab",
        },
    )


async def get_index(name: str) -> tuple[Index, bool]:
    now = monotonic()
    if name in _cache and now < _cache[name][0]:
        _cache.move_to_end(name)
        return _cache[name][1], True
    try:
        async with (
            asyncio.timeout(12),
            index_client() as client,
            client.stream("GET", index_url(name)) as response,
        ):
            if response.status_code == 404:
                raise IndexErrorResponse(404, "Package not found on public PyPI.")
            if response.status_code in (403, 429):
                raise IndexErrorResponse(
                    429, "PyPI limited this request. Try again later."
                )
            if (
                response.status_code != 200
                or response.headers.get("content-encoding", "identity") != "identity"
            ):
                raise IndexErrorResponse(
                    502, "Unexpected PyPI response. Try again later."
                )
            body = bytearray()
            async for chunk in response.aiter_bytes():
                if len(body) + len(chunk) > MAX_INDEX:
                    raise IndexErrorResponse(
                        502, "PyPI metadata exceeds the 4 MiB limit."
                    )
                body.extend(chunk)
    except (TimeoutError, httpx2.TimeoutException) as exc:
        raise IndexErrorResponse(504, "PyPI timed out. Try again.") from exc
    except httpx2.HTTPError as exc:
        raise IndexErrorResponse(
            502, "Could not reach PyPI. Check the connection."
        ) from exc
    index = await run_in_threadpool(parse_index, name, bytes(body))
    _cache[name] = (monotonic() + CACHE_SECONDS, index)
    _cache.move_to_end(name)
    if len(_cache) > CACHE_SIZE:
        _cache.popitem(last=False)
    return index, False
