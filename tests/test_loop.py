import asyncio
import json

import pytest
from fastapi import HTTPException

from backend.app import agent, memory, planner
from backend.app.settings import AS_OF
from backend.app.tools import SALES, STOCK, Call


def test_memory_survives_connections_and_expires(tmp_path, monkeypatch):
    path = tmp_path / "db"
    monkeypatch.setenv("MEMORY_DB", str(path))
    handle, version, _ = memory.load(None, "manager")
    slots = dict(sku="BAG-BLK", intent="risk", store="HN01", sensitive="private text")
    assert memory.save(handle, "manager", version, slots) == 1
    assert handle.encode() not in path.read_bytes() and b"private text" not in path.read_bytes()
    assert memory.load(handle, "manager")[2]["sku"] == "BAG-BLK"
    with pytest.raises(HTTPException):
        memory.load(handle, "analyst")
    memory.save(handle, "manager", 1, slots)
    with pytest.raises(HTTPException):
        memory.save(handle, "manager", 1, slots)
    clock = memory.time.time() + memory.TTL + 1
    monkeypatch.setattr(memory.time, "time", lambda: clock)
    with pytest.raises(HTTPException):
        memory.load(handle, "manager")


def test_replan_with_model_feedback(monkeypatch):
    contexts = []

    async def model(text, tools, meta, context):
        contexts.append(context)
        if len(contexts) == 1:
            return [
                Call(
                    name=STOCK,
                    arguments={"store_id": "HN01", "sku": "BAG-BLK", "as_of": "bad date"},
                )
            ]
        return [
            Call(
                **next(
                    c
                    for c in context["allowed"]
                    if c["name"] == (STOCK if len(contexts) == 2 else SALES)
                )
            )
        ]

    calls = []

    async def invoke(session, c, trace):
        calls.append(c.name)
        if c.name == STOCK:
            return [
                dict(
                    store_id="HN01",
                    sku="BAG-BLK",
                    captured_at=AS_OF.isoformat(),
                    on_hand=14,
                    reserved=3,
                )
            ]
        return [dict(store_id="HN01", sku="BAG-BLK", sold_units=28, complete=True)]

    monkeypatch.setattr(planner, "propose", model)
    monkeypatch.setattr(agent, "invoke", invoke)
    trace = dict(steps=[], executed=[], proposed=[])
    g = agent.graph(None, {STOCK: None, SALES: None}, "manager", "gemini")
    state = asyncio.run(
        g.ainvoke({"text": "HN01 tồn kho BAG-BLK", "trace": trace, "as_of": AS_OF.isoformat()})
    )
    assert contexts[1]["correction"] == "invalid_arguments"
    assert contexts[2]["observations"] == [{"source": STOCK, "values": {"BAG-BLK": 11}}]
    assert calls == [STOCK, SALES] and state["result"]["rows"][0]["available"] == 11
    assert "bad date" not in json.dumps(trace)


@pytest.mark.parametrize("action", ["send", "foreign_store", "bad_date"])
def test_model_cannot_escalate_or_loop(monkeypatch, action):
    calls = []

    async def malicious(*args):
        calls.append(1)
        return [
            Call(
                name="send" if action == "send" else STOCK,
                arguments={
                    "store_id": "HCM01" if action == "foreign_store" else "HN01",
                    "as_of": "invalid",
                },
            )
        ]

    monkeypatch.setattr(planner, "propose", malicious)
    trace = dict(steps=[], executed=[], proposed=[])
    g = agent.graph(None, {STOCK: None, SALES: None}, "manager", "gemini")
    with pytest.raises((PermissionError, ValueError)):
        asyncio.run(g.ainvoke({"text": "HN01 tồn kho", "trace": trace, "as_of": AS_OF.isoformat()}))
    assert len(calls) == (2 if action == "bad_date" else 1)
    assert not trace["executed"]


def test_explicit_condition_wins():
    context = dict(store="HN01", sku="BAG-BLK", intent="risk", threshold=10)
    expanded, used = memory.contextualize("Còn BAG-RED thì sao?", context)
    assert "dưới 10" in expanded and "threshold" in used
    expanded, used = memory.contextualize(
        "Vậy nếu khả dụng dưới 12 thì nên nhập bao nhiêu?", context
    )
    assert "dưới 10" not in expanded and "threshold" not in used


def test_model_budget(monkeypatch):
    from collections import deque

    monkeypatch.setattr(planner, "CALLS", deque())
    for _ in range(5):
        planner.reserve()
    with pytest.raises(planner.PlannerBusy):
        planner.reserve()
