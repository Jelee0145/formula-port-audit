"""Local-only FastAPI service. Do not expose an unauthenticated live key."""
from typing import Literal
import asyncio
import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .audit import AuditError, MODEL, Strict, run
from .corpus import ROOT, SOURCES, pack, contracts, CASE_SETS, CONTRACT_SETS
from .cases import CASES, check

app = FastAPI(title="Formula Port Audit", version="0.1.0", docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
scope = os.getenv("FPA_CORPUS", "compact")
try:
    items = pack(scope)
except (OSError, ValueError) as error:
    raise RuntimeError("语料不全或哈希不符。请先执行 python -m app.corpus，或切回 compact。") from error
lock = asyncio.Lock()


class Job(Strict):
    case_id: Literal["M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08", "M09", "M10", "M11"]
    mode: Literal["sample", "full", "retrieval"]


@app.middleware("http")
async def bounds(request: Request, call_next):
    if request.method == "POST":
        origin = request.headers.get("origin")
        if origin and origin != f"{request.url.scheme}://{request.headers['host']}":
            return JSONResponse({"detail": "仅接受同源请求。"}, 403)
        size = request.headers.get("content-length", "")
        if not size.isdecimal() or int(size) > 2048:
            return JSONResponse({"detail": "请求必须小于 2 KiB。"}, 413)
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"detail": "仅接受 JSON。"}, 415)
    answer = await call_next(request)
    answer.headers["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; "
                                                "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
    answer.headers["X-Content-Type-Options"] = "nosniff"
    answer.headers["Cache-Control"] = "no-store"
    return answer


@app.get("/")
def index():
    return FileResponse(ROOT/"static/index.html")


@app.get("/api/catalog")
def catalog():
    return dict(contracts={k:list(contracts(k)) for k in CONTRACT_SETS}, case_sets=CASE_SETS,
                cases=CASES, scope=scope, configured=bool(os.getenv("SUBQ_API_KEY", "").strip()),
                model=MODEL, sources=[{k:s[k] for k in ("title","url","license","sha256","version")} for s in SOURCES],
                passages=len(items), characters=sum(len(p["text"]) for p in items.values()))


@app.get("/api/check/{cid}")
def counterexample(cid: str):
    if cid not in CASES:
        raise HTTPException(404, "未知用例")
    return check(cid)


@app.post("/api/audit")
async def audit(job: Job):
    try:
        if job.mode == "sample":
            return await run(job.case_id, job.mode, items)
        if lock.locked():
            raise AuditError(429, "另一个实测正在运行。请稍后再试。")
        async with lock:
            return await run(job.case_id, job.mode, items)
    except AuditError as e:
        return JSONResponse({"detail": str(e), "completed_rounds": e.rounds}, status_code=e.status)
