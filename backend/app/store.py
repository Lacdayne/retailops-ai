import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from .settings import AS_OF, SKUS, START, STORE


def connect():
    return psycopg.connect(
        host=os.getenv("PGHOST", "127.0.0.1"),
        port=os.getenv("PGPORT", "55432"),
        dbname="retail",
        user="retail_reader",
        password=os.environ["DB_READER_PASSWORD"],
        connect_timeout=4,
        row_factory=dict_row,
        options="-c timezone=Asia/Ho_Chi_Minh -c statement_timeout=3000",
    )


def read(kind: str, store: str, sku: str | None = None):
    if store != STORE:
        raise PermissionError("store_denied")
    if sku is not None and sku not in SKUS:
        raise ValueError("unknown_sku")
    query = {"sales": "sales.sql", "stock": "stock.sql"}[kind]
    with connect() as db:
        rows = db.execute(
            (Path("db") / query).read_text(),
            {"store": store, "sku": sku, "day": START.date(), "start": START, "end": AS_OF},
        ).fetchall()
    if not rows or len(rows) > 100:
        raise ValueError("empty_or_truncated")
    return rows
