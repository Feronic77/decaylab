import logging
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from backend import backtest, history, trial_history
from backend.analysis import ROOT, SAMPLES, analyze
from backend.github import ImportFailure, inspect_repository
from backend.manifests import MAX_BYTES, ManifestError, inspect_manifest
from backend.pypi import IndexErrorResponse, get_index
from backend.report import repository_report
from backend.runtime import PythonTarget, RuntimeCheck, compare, declarations

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    history.migrate()
    yield


MAX_API_BYTES = 1024 * 1024


class RequestBoundary:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        consumed = 0

        async def limited() -> Message:
            nonlocal consumed
            message = await receive()
            consumed += len(message.get("body", b""))
            if consumed > MAX_API_BYTES:
                raise HTTPException(413, "Request exceeds 1 MiB.")
            return message

        async def headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                fields = MutableHeaders(scope=message)
                fields["X-Content-Type-Options"] = "nosniff"
                fields["X-Frame-Options"] = "DENY"
                fields["Referrer-Policy"] = "no-referrer"
                if scope["path"].startswith("/api/"):
                    fields["Cache-Control"] = "no-store"
            await send(message)

        await self.app(scope, limited, headers)


app = FastAPI(title="DecayLab", version="0.1.0", lifespan=lifespan)
app.add_middleware(RequestBoundary)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


@app.exception_handler(RequestValidationError)
async def invalid_request(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Framework validation errors can contain the submitted field value.
    return JSONResponse(
        status_code=422,
        content={"detail": "Invalid request. Check the supplied fields and format."},
    )


@app.exception_handler(sqlite3.OperationalError)
async def history_unavailable(
    request: Request, exc: sqlite3.OperationalError
) -> JSONResponse:
    logger.warning(
        "History unavailable (%s)", getattr(exc, "sqlite_errorname", "SQLITE_ERROR")
    )
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Local history is unavailable. Check database access and retry."
        },
    )


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sample: str


@app.get("/api/samples")
def samples() -> dict[str, str]:
    return SAMPLES


@app.get("/api/samples/{sample}")
def preview(sample: str) -> dict[str, Any]:
    if sample not in SAMPLES:
        raise HTTPException(404, "Unknown sample")
    try:
        return analyze(sample)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        logger.exception("Invalid sample %s", sample)
        raise HTTPException(
            409, "Sample metadata is missing or inconsistent. Refresh the snapshot."
        ) from exc


@app.post("/api/analyses", status_code=201)
def create(selection: Selection) -> dict[str, Any]:
    return history.save(preview(selection.sample))


@app.get("/api/analyses")
def recent() -> list[dict[str, Any]]:
    return history.recent()


@app.get("/api/analyses/{key}")
def detail(key: int) -> dict[str, Any]:
    result = history.read(key) if 0 < key <= 2**63 - 1 else None
    if not result:
        raise HTTPException(404, "Analysis not found")
    return result


@app.post(
    "/api/manifests/{filename}",
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"text/plain": {"schema": {"type": "string"}}},
        }
    },
)
async def local_manifest(filename: str, request: Request) -> dict[str, Any]:
    if (
        request.headers.get("content-type", "").partition(";")[0].strip().lower()
        != "text/plain"
    ):
        raise HTTPException(415, "Send the file as plain UTF-8 text.")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "File exceeds 64 KiB.")
        body.extend(chunk)
    try:
        return await run_in_threadpool(inspect_manifest, filename, bytes(body))
    except ManifestError as exc:
        raise HTTPException(422, str(exc)) from exc


class Repository(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=200)
    url: str


@app.post("/api/github")
async def github_import(selection: Repository) -> dict[str, Any]:
    try:
        return await inspect_repository(selection.url)
    except ImportFailure as exc:
        raise HTTPException(exc.status, str(exc)) from exc


@app.post("/api/runtime")
async def runtime_check(check: RuntimeCheck) -> dict[str, Any]:
    try:
        context = await run_in_threadpool(declarations, check)
        index, cached = await get_index(context["name"])
        return await run_in_threadpool(compare, context, index, cached)
    except IndexErrorResponse as exc:
        raise HTTPException(exc.status, str(exc)) from exc
    except (ValueError, RecursionError, OverflowError) as exc:
        raise HTTPException(
            422, "Invalid requirement, marker or Python constraint."
        ) from exc


class ReportSelection(Selection):
    target: PythonTarget
    analysis_id: int | None = None
    captured: str | None = None


@app.post("/api/runtime/report")
def runtime_report(selection: ReportSelection) -> dict[str, Any]:
    snapshot = (
        detail(selection.analysis_id)
        if selection.analysis_id is not None
        else preview(selection.sample)
    )
    try:
        if snapshot["sample"] != selection.sample or (
            selection.captured is not None
            and snapshot["provenance"]["captured"] != selection.captured
        ):
            raise HTTPException(409, "Snapshot changed. Reopen the analysis and retry.")
        return repository_report(snapshot, selection.target)
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(
            409, "This snapshot lacks valid comparison metadata."
        ) from exc


@app.get("/api/backtests")
def backtest_choices() -> list[dict[str, Any]]:
    return backtest.selections()


@app.get("/api/backtests/{commit}/{runtime}")
def historical_report(commit: str, runtime: str) -> dict[str, Any]:
    try:
        return backtest.report(commit, runtime)
    except KeyError as exc:
        raise HTTPException(404, "Unknown historical selection") from exc
    except (ValueError, StopIteration) as exc:
        raise HTTPException(409, "Historical evidence mismatch") from exc


@app.get("/api/trials")
def list_trials() -> list[dict[str, Any]]:
    return trial_history.recent()


@app.get("/api/trials/{run_id}")
def trial_details(run_id: str) -> dict[str, Any]:
    result = trial_history.read(run_id)
    if result is None:
        raise HTTPException(404, "Trial run unavailable")
    return result


dist = ROOT / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True))
