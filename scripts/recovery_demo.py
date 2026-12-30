"""Demonstrate the recovery branch by omitting exactly one valid row after reading MCP."""

import json
import os
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import agent
from backend.app.main import app
from backend.app.tools import STOCK

real = agent.invoke


async def omit(session, call, trace):
    rows = await real(session, call, trace)
    if call.name == STOCK and not call.arguments.get("sku"):
        return [r for r in rows if r["sku"] != "BAG-BLK"]
    return rows


if __name__ == "__main__":
    assert os.getenv("LLM_MODE", "mock") == "mock"
    question = "HN01 có những SKU nào có nguy cơ hết hàng? Đề xuất nhập hàng."
    with patch.object(agent, "invoke", omit), TestClient(app) as client:
        answer = (
            client.post(
                "/api/v1/chat",
                json={"question": question},
                headers={"Authorization": "Bearer " + os.environ["MANAGER_TOKEN"]},
            )
            .raise_for_status()
            .json()
        )
    answer.pop("conversation_id")
    calls = answer["trace"]["executed"]
    assert [r["arguments"].get("sku") for r in calls if r["name"] == STOCK] == [None, "BAG-BLK"]
    assert next(r["suggested_qty"] for r in answer["rows"] if r["sku"] == "BAG-BLK") == 12
    Path("evaluations/recovery.json").write_text(
        json.dumps(
            dict(
                id="recovery",
                question=question,
                actual=answer,
                scenario="MOCK planner with one omitted stock row after the initial MCP call",
            ),
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    print("Recovered BAG-BLK through a targeted MCP request.")
