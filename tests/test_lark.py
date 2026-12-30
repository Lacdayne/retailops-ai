"""No network access. Exercise the real adapter through a local httpx transport."""

import json
from pathlib import Path

import httpx
import pytest
from fastapi import HTTPException

from backend.app import approval, lark
from backend.app.main import Reply


@pytest.fixture
def live(tmp_path, monkeypatch):
    monkeypatch.setenv("REPORT_DB", str(tmp_path / "report.sqlite"))
    monkeypatch.setenv("LARK_DELIVERY_MODE", "live")
    monkeypatch.setenv("LARK_APP_ID", "cli_dummy1234")
    monkeypatch.setenv("LARK_APP_SECRET", "test-only")
    monkeypatch.setenv("LARK_CHAT_ID", "oc_example123")
    monkeypatch.setattr(lark, "_cache", None)
    reply = Reply(
        **json.loads(Path("evaluations/demo-mock.json").read_text())["cases"][-1]["actual"]
    )
    return approval.prepare_business_report(reply, "manager")


def approve(r):
    for role, action in (("manager", "submit"), ("approver", "approve")):
        approval.action(r["id"], role, action, r["fingerprint"])


def deliver(r, confirm=True):
    return approval.action(r["id"], "approver", "deliver", r["fingerprint"], confirm)


def test_confirmation_and_immutable_destination(live, monkeypatch):
    monkeypatch.setattr(lark, "send", lambda *a: pytest.fail("unexpected send"))
    with pytest.raises(HTTPException):
        deliver(live)
    approve(live)
    with pytest.raises(HTTPException):
        deliver(live, False)
    monkeypatch.setenv("LARK_CHAT_ID", "oc_second0000")
    with pytest.raises(HTTPException):
        deliver(live)
    monkeypatch.setenv("LARK_DELIVERY_MODE", "mock")
    with pytest.raises(HTTPException):
        deliver(live)


@pytest.mark.parametrize(
    "scenario,state",
    [
        ("ok", "sent"),
        ("token_refresh", "sent"),
        ("timeout", "unknown"),
        ("rejected", "failed"),
        ("invalid", "unknown"),
        ("different_chat", "unknown"),
        ("server_error", "unknown"),
    ],
)
def test_http_protocol(live, monkeypatch, scenario, state):
    auth = []
    posts = []

    def respond(req):
        assert req.url.host == "open.larksuite.com" and req.method == "POST"
        if req.url.path.endswith("tenant_access_token/internal"):
            auth.append(1)
            return httpx.Response(
                200, json={"code": 0, "tenant_access_token": "dummy", "expire": 7200}
            )
        assert (
            req.url.path == "/open-apis/im/v1/messages"
            and req.url.params["receive_id_type"] == "chat_id"
        )
        body = json.loads(req.content)
        assert req.headers["Authorization"] == "Bearer dummy"
        assert body["receive_id"] == "oc_example123"
        assert body["uuid"] == live["id"] and body["msg_type"] == "text"
        assert json.loads(body["content"]) == {"text": live["payload"]["message"]}
        posts.append(body["uuid"])
        if scenario == "timeout":
            raise httpx.ReadTimeout("simulated")
        if scenario == "token_refresh" and len(posts) == 1:
            return httpx.Response(401, json={"code": 99991663})
        if scenario == "rejected":
            return httpx.Response(403, json={"code": 99991672})
        if scenario == "server_error":
            return httpx.Response(503, json={"code": 12})
        if scenario == "invalid":
            return httpx.Response(200, json={"code": 0})
        return httpx.Response(
            200,
            json={
                "code": 0,
                "data": {
                    "message_id": "om_dummy",
                    "chat_id": "oc_other" if scenario == "different_chat" else "oc_example123",
                },
            },
        )

    cls = httpx.Client
    monkeypatch.setattr(
        httpx, "Client", lambda **kw: cls(transport=httpx.MockTransport(respond), **kw)
    )
    approve(live)
    assert live["mode"] == "LIVE" and "12 sản phẩm" in live["payload"]["message"]
    for _ in range(2):
        assert deliver(live)["state"] == state
    assert len(posts) == len(auth) == (2 if scenario == "token_refresh" else 1)


def test_live_requires_config(live, monkeypatch):
    monkeypatch.delenv("LARK_CHAT_ID")
    with pytest.raises(HTTPException):
        lark.target()
