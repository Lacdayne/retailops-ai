import asyncio
import hmac
import json
import logging
import os
import time
import uuid
from collections import OrderedDict, defaultdict, deque
from contextlib import AsyncExitStack, asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi import Path as PathParam
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

from . import lark, memory
from .agent import graph, stop
from .planner import PlannerBusy
from .rag import COLLECTION, client
from .settings import AS_OF
from .store import connect
from .tools import connection


class Chat(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    conversation_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{48}$")
    question: str = Field(min_length=3, max_length=500)


class Reply(BaseModel):
    conversation_id: str | None = None
    turn: int = 0
    status: Literal["ok", "denied", "unsupported", "clarify", "unavailable"]
    request_id: str
    as_of: str
    intent: str
    answer: str
    rows: list[dict]
    sources: list[dict]
    trace: dict


bearer = HTTPBearer(auto_error=False)


def authorize(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    for name in ("manager", "analyst", "approver", "support"):
        secret = os.getenv(name.upper() + "_TOKEN")
        if (
            secret
            and credentials
            and hmac.compare_digest(secret.encode(), credentials.credentials.encode())
        ):
            return name
    raise HTTPException(401, "Invalid demo token")


Role = Annotated[str, Depends(authorize)]


@asynccontextmanager
async def lifespan(app):
    mode = os.getenv("LLM_MODE", "mock")
    if mode not in {"mock", "gemini"} or (mode == "gemini" and not os.getenv("GEMINI_API_KEY")):
        raise RuntimeError("Invalid model configuration")
    app.state.mode = mode
    app.state.results = OrderedDict()
    app.state.rates = defaultdict(deque)
    app.state.graphs = {}
    async with AsyncExitStack() as resources:
        for role in ("manager", "analyst", "approver", "support"):
            if role == "support" and not os.getenv("SUPPORT_TOKEN"):
                continue
            session, tools = await resources.enter_async_context(connection(role))
            app.state.graphs[role] = graph(session, tools, role, mode)
        yield


app = FastAPI(title="RetailOps AI", version="0.3.0", lifespan=lifespan)
log = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def body_limit(request: Request, call_next):
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdigit() or int(size) > 8192:
            return JSONResponse({"detail": "Request too large or missing length"}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    try:
        with connect() as c:
            if c.execute("select count(*) n from v_catalog").fetchone()["n"] < 1:
                raise ValueError
        if not client().count(COLLECTION).count:
            raise ValueError
    except Exception as exc:
        raise HTTPException(503, "Data not ready") from exc
    return {"status": "ready", "mode": app.state.mode}


@app.post("/api/v1/chat")
async def chat(body: Chat, role: Role) -> Reply:
    state = app.state
    now = time.monotonic()
    recent = state.rates[role]
    while recent and now - recent[0] > 60:
        recent.popleft()
    if len(recent) >= (5 if state.mode == "gemini" else 90):
        raise HTTPException(429, "Rate limited")
    recent.append(now)
    handle, version, slots = memory.load(body.conversation_id, role)
    text, used = memory.contextualize(body.question, slots)
    req = uuid.uuid4().hex
    trace = {
        "steps": [],
        "memory_used": used,
        "turn": version + 1,
        "mode": state.mode,
        "model": "deterministic-mock"
        if state.mode == "mock"
        else os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite"),
        "proposed": [],
        "executed": [],
        "tokens_in": None,
        "tokens_out": None,
        "cost_estimate": "N/A",
    }
    current = {
        "request_id": req,
        "text": text,
        "session_id": uuid.uuid4().hex,
        "trace": trace,
        "as_of": AS_OF.isoformat(),
    }
    try:
        async with asyncio.timeout(155):
            current = await state.graphs[role].ainvoke(current, config={"recursion_limit": 18})
        result = current["result"]
    except PlannerBusy as exc:
        raise HTTPException(429, "Wait for the model quota", headers={"Retry-After": "60"}) from exc
    except Exception as exc:
        trace["error"] = type(exc).__name__
        result = stop(body.question, "unavailable")
    trace.update(
        ms=round((time.monotonic() - now) * 1000, 1),
        sources=[s["chunk_id"] for s in result["sources"]],
        status=result["status"],
    )
    if result["status"] == "ok":
        if current.get("store_id"):
            slots = dict(
                store=current["store_id"],
                sku=current["sku"],
                pair=current["pair"],
                intent=current["intent"],
                threshold=current["threshold"],
            )
        version = memory.save(handle, role, version, slots)
    trace["turn"] = version
    reply = Reply(
        conversation_id=handle if version else None,
        turn=version,
        **result,
        request_id=req,
        trace=trace,
        as_of=current["as_of"],
        intent=current.get("intent", "stopped"),
    )
    log.info(json.dumps(dict(request_id=req, **trace)))
    state.results[req] = (role, reply)
    if len(state.results) > 200:
        state.results.popitem(last=False)
    return reply


class Forget(BaseModel):
    conversation_id: str = Field(pattern=r"^[0-9a-f]{48}$")


@app.post("/api/v1/conversations/forget")
def clear(body: Forget, role: Role):
    memory.forget(body.conversation_id, role)
    return {"forgotten": True}


@app.get("/api/v1/traces/{request_id}")
def trace(request_id: str, role: Role):
    row = app.state.results.get(request_id)
    if not row or row[0] != role:
        raise HTTPException(404, "Not found")
    return row[1].trace


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirm_live: bool = Field(default=False, strict=True)
    action: Literal["submit", "approve", "reject", "deliver"]
    fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")


@app.post("/api/v1/reports/{request_id}/prepare")
def prepare(request_id: str, role: Role):
    from .approval import prepare_business_report

    if role != "manager":
        raise HTTPException(403)
    saved = app.state.results.get(request_id)
    if not saved or saved[0] != role:
        raise HTTPException(404)
    return prepare_business_report(saved[1], role)


@app.get("/api/v1/reports")
def list_reports(role: Role):
    from .approval import reports

    return reports(role)


@app.post("/api/v1/reports/{report_id}")
def decide(report_id: str, decision: Decision, role: Role):
    from .approval import action

    return action(report_id, role, decision.action, decision.fingerprint, decision.confirm_live)


@app.get("/api/v1/session")
async def stats(role: Role):
    from math import ceil

    items = [r.trace for owner, r in app.state.results.values() if owner == role]
    times = sorted(t["ms"] for t in items)
    calls = [c for trace in items for c in trace["executed"]]
    return dict(
        role=role,
        delivery=lark.mode(),
        mode=app.state.mode,
        requests=len(items),
        errors=sum(t["status"] == "unavailable" for t in items),
        p50=times[ceil(len(times) * 0.50) - 1] if times else None,
        p95=times[ceil(len(times) * 0.95) - 1] if times else None,
        tokens=sum(t.get("tokens_total", 0) or 0 for t in items),
        tools_ok=sum(c["status"] == "ok" for c in calls),
        tools=len(calls),
        cost="N/A",
    )


@app.get("/", include_in_schema=False)
def ui():
    from pathlib import Path

    from fastapi.responses import FileResponse

    path = Path("frontend/dist/index.html")
    if not path.is_file():
        raise HTTPException(503, "Build the frontend first")
    return FileResponse(path, media_type="text/html")


@app.get("/api/v1/finance/weekly")
def weekly(role: Role):
    from .finance import overview

    try:
        return overview(role)
    except PermissionError as exc:
        raise HTTPException(403, "Restricted report") from exc
    except Exception as exc:
        raise HTTPException(503, "Could not reconcile report") from exc


@app.get("/api/v1/finance/orders/{order_id}")
def order_details(order_id: Annotated[int, PathParam(gt=0, le=9223372036854775807)], role: Role):
    from .finance import get_order_details

    try:
        lines = get_order_details(order_id, role)
    except PermissionError as exc:
        raise HTTPException(403, "Restricted order") from exc
    except Exception as exc:
        raise HTTPException(503, "Orders unavailable") from exc
    if not lines:
        raise HTTPException(404, "Order outside report scope")
    return {"lines": lines}
