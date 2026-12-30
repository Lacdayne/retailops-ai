"""Fixed-domain Lark adapter, called only by the approval ledger."""

import hashlib
import json
import os
import re
import threading
import time

import httpx
from fastapi import HTTPException

MOCK_DESTINATION = "MOCK · Cung ứng HN01"
API = "https://open.larksuite.com/open-apis/"
LOCK = threading.Lock()
_cache = None


def mode():
    name = os.getenv("LARK_DELIVERY_MODE", "mock").lower()
    if name not in ("mock", "live"):
        raise HTTPException(503, "Invalid delivery mode")
    return name.upper()


def target():
    if mode() == "MOCK":
        return dict(mode="MOCK", destination=MOCK_DESTINATION)
    app = os.getenv("LARK_APP_ID", "")
    chat = os.getenv("LARK_CHAT_ID", "")
    if not (
        re.fullmatch(r"cli_[a-zA-Z0-9]{8,64}", app)
        and re.fullmatch(r"oc_[a-zA-Z0-9_-]{8,80}", chat)
        and os.getenv("LARK_APP_SECRET")
    ):
        raise HTTPException(503, "Missing Lark sandbox configuration")
    return dict(
        mode="LIVE", destination=chat, app_fingerprint=hashlib.sha256(app.encode()).hexdigest()
    )


def message(reply):
    lines = [
        "RetailOps AI · Báo cáo nhập hàng thử nghiệm HN01",
        "Dữ liệu giả lập · Chốt " + reply.as_of,
        "Đề xuất theo SKU",
    ]
    for r in reply.rows:
        qty = r["suggested_qty"]
        reason = {
            "new_listing": "mới lên kệ",
            "missing_days": "thiếu ngày bán",
            "possible_stockout": "không bán và không có tồn",
            "invalid_quantities": "tồn kho chưa hợp lệ",
            "missing_snapshot": "thiếu tồn kho đúng mốc",
            "no_sales": "không phát sinh bán hàng",
            "sufficient": "đủ tồn",
            "below_target": "dưới mục tiêu",
            "before_delivery": "thiếu trước khi giao",
            "out_of_stock": "đã hết hàng",
            "seven_day_risk": "nguy cơ hết hàng trong 7 ngày",
        }.get(r.get("reason"), "kiểm tra dữ liệu")
        value = "cần kiểm tra" if qty is None else f"{qty} sản phẩm"
        lines.append(f"• {r['sku']} · {value} · {reason}")
    lines.extend(["Căn cứ " + reply.sources[0]["chunk_id"], "Chỉ là đề xuất. Chưa tạo đơn mua."])
    return "\n".join(lines)


def tenant(client, force=False):
    global _cache
    app = os.environ["LARK_APP_ID"]
    secret = os.environ["LARK_APP_SECRET"]
    marker = hashlib.sha256((app + ":" + secret).encode()).digest()
    with LOCK:
        if not force and _cache and _cache[0] == marker and _cache[1] > time.monotonic():
            return _cache[2]
        resp = client.post(
            "auth/v3/tenant_access_token/internal", json={"app_id": app, "app_secret": secret}
        )
        resp.raise_for_status()
        body = resp.json()
        if body.get("code") != 0 or not body.get("tenant_access_token"):
            raise ValueError("tenant_token_unavailable")
        token = body["tenant_access_token"]
        _cache = (marker, time.monotonic() + max(0, int(body["expire"]) - 120), token)
        return token


def send(ident, payload):
    config = target()
    if config["mode"] != "LIVE" or any(payload.get(k) != v for k, v in config.items()):
        return {"code": -1}
    request = {
        "receive_id": config["destination"],
        "msg_type": "text",
        "content": json.dumps({"text": payload["message"]}, ensure_ascii=False),
        "uuid": ident,
    }
    with httpx.Client(base_url=API, follow_redirects=False, timeout=10) as client:
        for retry in (False, True):
            try:
                token = tenant(client, force=retry)
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                return {"code": -2}
            if int(time.time()) >= payload["expires"]:
                return {"code": -3}
            try:
                resp = client.post(
                    "im/v1/messages",
                    params={"receive_id_type": "chat_id"},
                    headers={"Authorization": "Bearer " + token},
                    json=request,
                )
                if resp.status_code >= 500 or resp.status_code in (408, 429) or resp.is_redirect:
                    return {}
                body = resp.json()
                code = body.get("code")
                if type(code) is not int:
                    return {}
                if code in (99991663, 99991664) and not retry:
                    continue
                if code != 0:
                    return {"code": code}
                data = body.get("data", {})
                mid = data.get("message_id")
                if (
                    resp.is_success
                    and isinstance(mid, str)
                    and mid.strip()
                    and data.get("chat_id", config["destination"]) == config["destination"]
                ):
                    return {"code": 0, "message_id": mid}
                return {}
            except (httpx.HTTPError, ValueError, TypeError, AttributeError):
                return {}
    return {}
