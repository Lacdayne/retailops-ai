import os
import sys
import time
from contextlib import asynccontextmanager
from datetime import timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.shared.exceptions import McpError
from pydantic import BaseModel, ConfigDict

from mcp_server.server import Result

from .settings import AS_OF, START, STORE

SALES = "get_sku_sales"
STOCK = "get_product_inventory"
DOCS = "search_internal_documents"
NAMES = (SALES, STOCK, DOCS)
SOURCES = {SALES: "postgres.sales", STOCK: "postgres.inventory", DOCS: "qdrant"}


class Call(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    arguments: dict


CUTOFF = AS_OF.isoformat()


def expected(names, sku=None, query="Quy định nhập hàng theo lô", at=CUTOFF):
    common = {"store_id": STORE}
    if sku:
        common["sku"] = sku
    args = {
        SALES: dict(common, start_date=START.date().isoformat(), end_date=AS_OF.date().isoformat()),
        STOCK: dict(common, as_of=AS_OF.isoformat()),
        DOCS: {"query": query, "as_of": at},
    }
    return [Call(name=n, arguments=args[n]) for n in names]


@asynccontextmanager
async def connection(role):
    # The sole session authority is the spawning process. No API or admin credentials.
    env = {
        k: os.environ[k]
        for k in ("DB_READER_PASSWORD", "PGHOST", "PGPORT", "QDRANT_URL", "SSL_CERT_FILE")
        if k in os.environ
    }
    env.update(RETAIL_SESSION_ROLE=role, OPENBLAS_NUM_THREADS="1", TOKENIZERS_PARALLELISM="false")
    spec = StdioServerParameters(command=sys.executable, args=["-m", "mcp_server.server"], env=env)
    async with (
        stdio_client(spec) as (rx, tx),
        ClientSession(rx, tx, read_timeout_seconds=timedelta(seconds=35)) as session,
    ):
        await session.initialize()
        listing = await session.list_tools()
        tools = {t.name: t for t in listing.tools}
        if (
            set(tools) != set(NAMES)
            or listing.nextCursor
            or len(listing.tools) != 3
            or not all(
                t.inputSchema and t.outputSchema and t.annotations.readOnlyHint
                for t in tools.values()
            )
        ):
            raise RuntimeError("unexpected_tool_schema")
        yield session, tools


class TemporaryReadError(Exception):
    pass


async def invoke(session, call, trace):
    before = time.monotonic()
    entry = {
        "name": call.name,
        "arguments": {k: v for k, v in call.arguments.items() if k != "query"},
        "status": "error",
    }
    trace.append(entry)
    try:
        try:
            raw = await session.call_tool(call.name, call.arguments)
        except McpError as exc:
            if exc.error.code == 408:
                raise TemporaryReadError(call.name) from exc
            raise
        if raw.isError or not raw.structuredContent:
            raise ValueError("tool_validation_failed")
        data = Result.model_validate(raw.structuredContent)
        entry.update(status=data.status, source=data.source)
        if data.status == "unavailable":
            raise TemporaryReadError(call.name)
        if data.status == "denied":
            raise PermissionError("denied")
        if (
            data.status != "ok"
            or not data.complete
            or data.source != SOURCES[call.name]
            or data.as_of != call.arguments.get("as_of", AS_OF.isoformat())
        ):
            raise ValueError("invalid_tool_evidence")
        return data.rows
    finally:
        entry["ms"] = round((time.monotonic() - before) * 1000, 1)
