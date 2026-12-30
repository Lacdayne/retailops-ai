"""Read-only sandbox preflight. Does not list groups, read messages or dispatch anything."""

import json

import httpx

from backend.app.lark import API, tenant


def check():
    with httpx.Client(base_url=API, follow_redirects=False, timeout=15) as client:
        token = tenant(client)
        r = client.get("bot/v3/info/", headers={"Authorization": "Bearer " + token})
        body = r.json()
        result = dict(
            tenant_token_obtained=bool(token),
            bot_http=r.status_code,
            bot_code=body.get("code"),
            bot_record_present=bool(body.get("bot")),
            activation_value=body.get("bot", {}).get("activate_status"),
            delivery_tested=False,
        )
    print(json.dumps(result, indent=2))
    if not (r.is_success and body.get("code") == 0 and result["bot_record_present"]):
        raise SystemExit(1)


if __name__ == "__main__":
    check()
