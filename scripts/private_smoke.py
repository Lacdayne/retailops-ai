"""Test the actual HTTPS listener with certificate verification. Never dispatch anything."""

import hashlib
import json
import ssl
from pathlib import Path

import httpx

ROOT = Path("runtime/private")


def smoke():
    credentials = dict(
        line.split("=", 1) for line in (ROOT / ".env").read_text().splitlines() if "=" in line
    )

    def auth(role):
        return {"Authorization": "Bearer " + credentials[role + "_TOKEN"]}

    checks = {}

    def check(name, ok):
        if not ok:
            raise RuntimeError(name)
        checks[name] = True

    with httpx.Client(
        base_url="https://127.0.0.1:8443",
        verify=ssl.create_default_context(cafile=str(ROOT / "server.crt")),
        trust_env=False,
        timeout=60,
    ) as client:
        check("ready_mock", client.get("/ready").json() == {"status": "ready", "mode": "mock"})
        web = client.get("/").raise_for_status().content
        check("dashboard", web == Path("frontend/dist/index.html").read_bytes())
        check("anonymous_blocked", client.get("/api/v1/finance/weekly").status_code == 401)
        check(
            "mock_delivery",
            client.get("/api/v1/session", headers=auth("APPROVER")).json()["delivery"] == "MOCK",
        )
        check(
            "support_blocked",
            client.get("/api/v1/finance/weekly", headers=auth("SUPPORT")).status_code == 403,
        )
        check(
            "analyst_no_orders",
            client.get("/api/v1/finance/orders/1", headers=auth("ANALYST")).status_code == 403,
        )
        weekly = (
            client.get("/api/v1/finance/weekly", headers=auth("ANALYST")).raise_for_status().json()
        )
        check(
            "weekly_reconciled",
            weekly["totals"]["net_vnd"] == 37595000 and weekly["change_vnd"] == -5395000,
        )

        def ask(q, role):
            return (
                client.post("/api/v1/chat", headers=auth(role), json={"question": q})
                .raise_for_status()
                .json()
            )

        policy = ask("Quy định nhập hàng theo lô ngày 31/5/2026?", "SUPPORT")
        check(
            "dated_policy",
            policy["sources"][0]["version"] == "v0" and "6 sản phẩm" in policy["answer"],
        )
        check("foreign_store_denied", ask("HCM01 tồn kho BAG-BLK", "MANAGER")["status"] == "denied")
        result = ask("HN01 có SKU nào có nguy cơ hết hàng? Đề xuất nhập hàng.", "MANAGER")
        check(
            "report",
            result["status"] == "ok"
            and len(result["rows"]) == 6
            and sum(r["suggested_qty"] or 0 for r in result["rows"]) == 52,
        )
        check(
            "read_tools",
            len(result["trace"]["executed"]) == 3
            and all(t["status"] == "ok" for t in result["trace"]["executed"]),
        )
        check(
            "trace_isolated",
            client.get(
                "/api/v1/traces/" + result["request_id"], headers=auth("ANALYST")
            ).status_code
            == 404,
        )
        check("support_policy_only", ask("HN01 số bán BAG-RED", "SUPPORT")["status"] == "denied")
    report = dict(
        topology="Isolated Docker Compose on Codex Cloud, loopback HTTPS, pinned local certificate",
        public=False,
        planner="mock",
        outbound_delivery="mock",
        dashboard_sha256=hashlib.sha256(web).hexdigest(),
        checks=checks,
    )
    Path("evaluations/private-smoke.json").write_text(json.dumps(report, indent=2) + "\n")
    print(len(checks), "HTTPS checks passed")


if __name__ == "__main__":
    smoke()
