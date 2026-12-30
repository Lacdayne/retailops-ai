"""Only spawned by the trusted local stdio client. No public network listener."""

import os
from datetime import date, datetime
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field

from backend.app.settings import AS_OF, START, STORE
from backend.app.store import read

server = FastMCP("RetailOps", log_level="ERROR")
RO = ToolAnnotations(
    readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False
)
Store = Annotated[str, Field(pattern="^[A-Z]{2,3}[0-9]{2}$")]
Sku = Annotated[str, Field(pattern="^[A-Z]{3,5}-[A-Z]{3}$")]


class Result(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["ok", "denied", "invalid", "unavailable"]
    source: str
    as_of: str
    rows: list[dict] = Field(default_factory=list, max_length=100)
    complete: bool = False


CUTOFF = AS_OF.isoformat()


def execute(source, fn, valid, store=STORE, at=CUTOFF):
    role = os.getenv("RETAIL_SESSION_ROLE")

    def result(status, rows=None):
        return Result(
            status=status, source=source, as_of=at, rows=rows or [], complete=status == "ok"
        )

    if (
        role not in {"manager", "analyst", "approver", "support"}
        or store != STORE
        or (role in {"approver", "support"} and source != "qdrant")
    ):
        return result("denied")
    if not valid:
        return result("invalid")
    try:
        return result("ok", fn())
    except (ValueError, KeyError):
        return result("invalid")
    except Exception:
        return result("unavailable")


@server.tool(annotations=RO)
def get_sku_sales(
    store_id: Store, start_date: date, end_date: date, sku: Sku | None = None
) -> Result:
    """Completed units by SKU. Pass 2026-06-01 inclusive through 2026-06-15 exclusive."""
    return execute(
        "postgres.sales",
        lambda: read("sales", store_id, sku),
        start_date == START.date() and end_date == AS_OF.date(),
        store_id,
    )


@server.tool(annotations=RO)
def get_product_inventory(store_id: Store, as_of: datetime, sku: Sku | None = None) -> Result:
    """Inventory snapshot for one store. Pass 2026-06-15T00:00:00+07:00."""
    return execute(
        "postgres.inventory", lambda: read("stock", store_id, sku), as_of == AS_OF, store_id
    )


@server.tool(annotations=RO)
def search_internal_documents(
    query: Annotated[str, Field(min_length=3, max_length=500)], as_of: datetime
) -> Result:
    """Search permitted policy sections at a specified Vietnam midnight."""
    from backend.app.rag import retrieve
    from backend.app.settings import TZ

    when = as_of.astimezone(TZ)
    return execute(
        "qdrant",
        lambda: retrieve(query, when.date()),
        as_of.tzinfo is not None and when.time() == AS_OF.time() and 2025 <= when.year <= 2028,
        at=when.isoformat(),
    )


if __name__ == "__main__":
    server.run(transport="stdio")
