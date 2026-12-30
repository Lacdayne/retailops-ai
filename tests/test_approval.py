import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi import HTTPException

from backend.app import approval as a
from backend.app.main import Reply


@pytest.fixture
def report(tmp_path, monkeypatch):
    monkeypatch.setenv("REPORT_DB", str(tmp_path / "test.db"))
    reply = Reply(
        **json.loads(Path("evaluations/demo-mock.json").read_text())["cases"][-1]["actual"]
    )
    row = a.prepare_business_report(reply, "manager")
    assert a.prepare_business_report(reply, "manager") == row
    assert a.reports("approver") == []
    assert row["payload"]["destination"] == a.DESTINATION and row["mode"] == "MOCK"
    return row


def act(row, verb, role="approver"):
    return a.action(row["id"], role, verb, row["fingerprint"])


def pending(r):
    assert act(r, "submit", "manager")["state"] == "pending"


def test_double_click(report, monkeypatch):
    pending(report)
    for _ in range(2):
        assert act(report, "approve")["state"] == "approved"
    calls = []
    real = a.mock_send

    def send(id, payload):
        calls.append(id)
        return real(id, payload)

    monkeypatch.setattr(a, "mock_send", send)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda _: act(report, "deliver"), range(2)))
    final = a.reports("approver")[0]
    assert final["state"] == "sent" and final["message_id"] == "mock_" + report["id"]
    assert calls == [report["id"]]


@pytest.mark.parametrize(
    "scenario", ["reject", "expired", "bad_role", "other_recipient", "edit", "bad_hash"]
)
def test_no_delivery(report, scenario, monkeypatch):
    monkeypatch.setattr(a, "mock_send", lambda *_: pytest.fail("unexpected dispatch"))
    pending(report)
    if scenario == "reject":
        assert act(report, "reject")["state"] == "rejected"
    if scenario == "expired":
        monkeypatch.setattr(a.time, "time", lambda: report["expires"])
        assert act(report, "approve")["state"] == "expired"
        assert act(report, "deliver")["state"] == "expired"
        return
    if scenario == "bad_role":
        with pytest.raises(HTTPException):
            act(report, "approve", "analyst")
    if scenario == "bad_hash":
        with pytest.raises(HTTPException):
            act(dict(report, fingerprint="0" * 64), "approve")
    if scenario in ("edit", "other_recipient"):
        act(report, "approve")
        with a.ledger() as db:
            body = report["payload"]
            body["destination" if scenario == "other_recipient" else "rows"] = "changed"
            db.execute("UPDATE reports SET payload=?", (json.dumps(body),))
    with pytest.raises(HTTPException):
        act(report, "deliver")


@pytest.mark.parametrize(
    "response,state", [(None, "unknown"), ({"code": 0}, "unknown"), ({"code": 400}, "failed")]
)
def test_uncertain(report, monkeypatch, response, state):
    pending(report)
    act(report, "approve")
    calls = []

    def send(*args):
        calls.append(args)
        if not response:
            raise TimeoutError
        return response

    monkeypatch.setattr(a, "mock_send", send)
    for _ in range(2):
        assert act(report, "deliver")["state"] == state
    assert len(calls) == 1 and a.reports("manager")[0]["message_id"] is None
