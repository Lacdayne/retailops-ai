"""Approval ledger with explicit, destination-bound delivery."""

import hashlib
import json
import os
import sqlite3
import time
import uuid
from contextlib import closing, contextmanager
from pathlib import Path

from fastapi import HTTPException

from . import lark
from .settings import AS_OF, SOURCE, STORE

DESTINATION = lark.MOCK_DESTINATION
TTL = 900


def digest(content):
    return hashlib.sha256(content.encode()).hexdigest()


@contextmanager
def ledger():
    path = Path(os.getenv("REPORT_DB", "runtime/approval.sqlite"))
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=5)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE IF NOT EXISTS reports (
            id TEXT PRIMARY KEY, request_id TEXT UNIQUE, payload TEXT, fingerprint TEXT,
            state TEXT, expires INTEGER, message_id TEXT UNIQUE)""")
        db.execute("""CREATE TABLE IF NOT EXISTS events (
            id TEXT, actor TEXT, state TEXT, ts INTEGER, fingerprint TEXT)""")
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM events WHERE ts < ?", (int(time.time()) - 30 * 86400,))
        db.execute("DELETE FROM reports WHERE expires < ?", (int(time.time()) - 30 * 86400,))
        for row in db.execute(
            "SELECT * FROM reports WHERE expires<=? AND state IN ('draft','pending','approved')",
            (int(time.time()),),
        ).fetchall():
            change(db, row, "system", "expired")
        yield db


def change(db, row, actor, state, mid=None):
    db.execute("UPDATE reports SET state=?,message_id=? WHERE id=?", (state, mid, row["id"]))
    db.execute(
        "INSERT INTO events VALUES (?,?,?,?,?)",
        (row["id"], actor, state, int(time.time()), row["fingerprint"]),
    )


def get(db, ident):
    row = db.execute("SELECT * FROM reports WHERE id=?", (ident,)).fetchone()
    if not row:
        raise HTTPException(404, "Unknown report")
    return row


def view(db, row):
    return {
        **dict(row),
        "payload": json.loads(row["payload"]),
        "mode": json.loads(row["payload"]).get("mode", "MOCK"),
        "events": [
            dict(x)
            for x in db.execute(
                "SELECT actor,state,ts FROM events WHERE id=? ORDER BY rowid", (row["id"],)
            )
        ],
    }


def prepare_business_report(reply, role):
    if role != "manager":
        raise HTTPException(403)
    if (
        reply.intent != "risk"
        or reply.status != "ok"
        or reply.as_of != AS_OF.isoformat()
        or [s["chunk_id"] for s in reply.sources] != [SOURCE]
        or not reply.rows
        or any(r["store_id"] != STORE or r["source"] != SOURCE for r in reply.rows)
        or not any(r.get("suggested_qty") for r in reply.rows)
    ):
        raise HTTPException(409, "Need a verified replenishment preview")
    expires = int(time.time()) + TTL
    body = json.dumps(
        dict(
            **lark.target(),
            message=lark.message(reply),
            store=STORE,
            as_of=reply.as_of,
            rows=reply.rows,
            source=SOURCE,
            expires=expires,
            request_id=reply.request_id,
        ),
        sort_keys=True,
        ensure_ascii=False,
    )
    with ledger() as db:
        existing = db.execute(
            "SELECT * FROM reports WHERE request_id=?", (reply.request_id,)
        ).fetchone()
        if existing:
            return view(db, existing)
        ident = uuid.uuid4().hex
        db.execute(
            "INSERT INTO reports VALUES (?,?,?,?,'draft',?,NULL)",
            (ident, reply.request_id, body, digest(body), expires),
        )
        row = get(db, ident)
        change(db, row, role, "draft")
        return view(db, row)


def reports(role):
    if role not in ("manager", "approver"):
        raise HTTPException(403)
    with ledger() as db:
        return [
            view(db, r)
            for r in db.execute(
                "SELECT * FROM reports WHERE (?='manager' OR state!='draft') ORDER BY rowid DESC LIMIT 50",
                (role,),
            )
        ]


def mock_send(ident, payload):
    assert payload["destination"] == DESTINATION
    return {"code": 0, "message_id": "mock_" + ident}


def action(ident, role, verb, fingerprint, confirm_live=False):
    required, before, after = {
        "submit": ("manager", "draft", "pending"),
        "reject": ("approver", "pending", "rejected"),
        "approve": ("approver", "pending", "approved"),
        "deliver": ("approver", "approved", "unknown"),
    }[verb]
    if role != required:
        raise HTTPException(403)
    with ledger() as db:
        row = get(db, ident)
        payload = json.loads(row["payload"])
        config = lark.target()
        if verb == "deliver" and config["mode"] == "LIVE" and not confirm_live:
            raise HTTPException(409, "Explicit live confirmation required")
        if (
            row["fingerprint"] != fingerprint
            or digest(row["payload"]) != fingerprint
            or any(payload.get(k) != v for k, v in config.items())
            or payload["expires"] != row["expires"]
            or payload["request_id"] != row["request_id"]
        ):
            raise HTTPException(409, "Changed report. Prepare a new preview.")
        if row["state"] != before:
            if row["state"] == after or row["state"] in ("sent", "failed", "expired"):
                return view(db, row)
            raise HTTPException(409, "Invalid transition")
        # Commit the uncertain state BEFORE dispatch. A crash cannot trigger a duplicate.
        change(db, row, role, after)
        if verb != "deliver":
            return view(db, get(db, ident))
    try:
        ack = lark.send(ident, payload) if config["mode"] == "LIVE" else mock_send(ident, payload)
    except (TimeoutError, ConnectionError):
        ack = {}
    mid = ack.get("message_id") if ack.get("code") == 0 else None
    with ledger() as db:
        row = get(db, ident)
        if mid:
            change(db, row, config["mode"].lower(), "sent", mid)
        elif ack.get("code") not in (None, 0):
            change(db, row, config["mode"].lower(), "failed")
        return view(db, get(db, ident))
