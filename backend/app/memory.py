"""Opaque conversation handles. Persist the minimum context, never chat text or observations."""

import hashlib
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path

from fastapi import HTTPException

from .settings import SKUS, STORE

TTL = 7 * 86400


@contextmanager
def database():
    file = Path(os.getenv("MEMORY_DB", "runtime/conversations.sqlite"))
    file.parent.mkdir(exist_ok=True, parents=True)
    with closing(sqlite3.connect(file, timeout=3)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS contexts (
        handle TEXT PRIMARY KEY, owner TEXT, version INTEGER, expires INTEGER, slots TEXT)""")
        db.execute("DELETE FROM contexts WHERE expires<=?", (int(time.time()),))
        yield db


def key(handle):
    return hashlib.sha256(handle.encode()).hexdigest()


def load(handle, role):
    if handle is None:
        return secrets.token_hex(24), 0, {}
    with database() as db:
        row = db.execute(
            "SELECT version,slots FROM contexts WHERE handle=? AND owner=?", (key(handle), role)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Unknown or expired conversation")
    return handle, row[0], json.loads(row[1])


def save(handle, role, version, slots):
    next_value = json.dumps(
        {k: slots[k] for k in ("store", "sku", "intent", "pair", "threshold") if k in slots}
    )
    expiry = int(time.time()) + TTL
    with database() as db:
        if not version:
            db.execute(
                "INSERT INTO contexts VALUES(?,?,1,?,?)", (key(handle), role, expiry, next_value)
            )
        else:
            updated = db.execute(
                """UPDATE contexts SET version=version+1,expires=?,slots=?
              WHERE handle=? AND owner=? AND version=?""",
                (expiry, next_value, key(handle), role, version),
            )
            if updated.rowcount != 1:
                raise HTTPException(409, "Conversation changed or expired")
    return version + 1


def forget(handle, role):
    with database() as db:
        removed = db.execute("DELETE FROM contexts WHERE handle=? AND owner=?", (key(handle), role))
    if removed.rowcount != 1:
        raise HTTPException(404, "Unknown or expired conversation")


def contextualize(text, slots):
    """Follow-ups inherit only validated slots. Explicit codes and stores always take priority."""
    if slots.get("store") != STORE:
        return text, []
    q = text.casefold()
    explicit_store = bool(re.search(r"\b[a-z]{2,5}\d{2,4}\b", q))
    code = bool(re.search(r"\b[a-z]{2,8}-[a-z0-9]{2,9}\b", q))
    follow = bool(
        re.search(
            r"^(còn |vậy |thế |thì |nó |thêm |cũng |với |what about |and |how about |then )|\b(mã này|mặt hàng này|sản phẩm này|mã đó|sku đó|it|this item|same item|cả hai|hai mã này)\b",
            q,
        )
    )
    if not follow or re.search(
        r"chính sách|quy định|quy trình|nghỉ phép|sop-|policy|procedure|gửi|đặt hàng|tạo đơn|send|delete|update",
        q,
    ):
        return text, []
    if not code and not re.search(
        r"nhập|hàng|mã|sku|bán|tồn|khả dụng|nguy cơ|stock|sold|available|order|replenish|cả hai", q
    ):
        return text, []
    en = bool(re.search(r"\b(what|how|and|then|item|sold|order|available)\b", q))
    extra = []
    used = []
    if not explicit_store:
        extra.append(STORE)
        used.append("store")
    if not code and not re.search("tất cả|mọi mã|all sku|all variants", q):
        if slots.get("sku") in SKUS:
            extra.append(slots["sku"])
            used.append("sku")
        elif slots.get("pair") and re.search("cả hai|hai mã này|both", q):
            extra.extend(["compare" if en else "so sánh", *slots["pair"]])
            used.append("pair")
        elif not re.search("tất cả|all ", q):
            return text, []
    if not re.search(
        "nguy cơ|hết hàng|nhập|bổ sung|bán|tồn|khả dụng|stock|risk|order|sold|sales|available|replenish",
        q,
    ):
        if slots.get("intent") == "risk":
            extra.append("reorder" if en else "đề xuất nhập")
            if slots.get("threshold") is not None and code and not re.search(r"nếu|\bif\b", q):
                extra.append(
                    ("if available below " if en else "nếu khả dụng dưới ")
                    + str(slots["threshold"])
                )
                used.append("threshold")
        else:
            extra.append("sales and available stock" if en else "số bán và tồn kho")
        used.append("intent")
    return " ".join([text, *extra]), used
