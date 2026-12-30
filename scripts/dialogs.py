"""Evaluate fixed dialog labels through FastAPI, real MCP, SQL and Qdrant. No provider calls."""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import app
from scripts.benchmark import timing

DATA = Path("data/benchmark/dialogs.psv")
SOURCES = {
    "old": "SOP-INV-01:v0:3",
    "current": "SOP-INV-01:v1:3",
    "receive": "SOP-REC-03:v1:1",
    "returns": "SOP-RET-02:v1:2",
}
TOOLS = {"S": "get_sku_sales", "I": "get_product_inventory", "D": "search_internal_documents"}
DAY = "2026-06-15"
GROUPS = {"D": "policies", "G": "guardrails", "Q": "quantities", "M": "follow-ups"}


def labels():
    with DATA.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="|"))


def expected_calls(c, day):
    calls = []
    for name in c["tools"].replace("-", ""):
        args = {}
        if name != "D":
            args["store_id"] = "HN01"
            if c["scope"] != "*":
                args["sku"] = c["scope"]
        if name == "S":
            args.update(start_date="2026-06-01", end_date=DAY)
        else:
            args["as_of"] = day + "T00:00:00+07:00"
        calls.append([TOOLS[name], args])
    return calls


def rows_match(spec, rows):
    if spec == "-":
        return not rows
    target = spec.split(",")
    if len(target) != len(rows):
        return False
    for item, r in zip(target, rows, strict=True):
        code, *values = item.split(":")
        keys = ["suggested_qty"] if len(values) == 1 else ["sold_units", "available"]
        if r.get("sku") != code or r.get("store_id") != "HN01":
            return False
        for key, v in zip(keys, values, strict=True):
            if key not in r or r[key] != (None if v == "na" else int(v)):
                return False
        if "na" in values and r.get("status") != "needs_review":
            return False
    return True


def exercise(api, c):
    def ask(text, handle=None):
        res = api.post(
            "/api/v1/chat",
            headers={"Authorization": "Bearer " + os.environ[c["role"].upper() + "_TOKEN"]},
            json={"question": text, "conversation_id": handle},
        )
        return res.raise_for_status().json()

    prior = None if c["prior"] == "-" else ask(c["prior"])
    x = ask(c["question"], prior["conversation_id"] if prior else None)
    trace = x["trace"]
    src, _, day = c["source"].partition("@")
    day = day or DAY
    tools = [[t["name"], t["arguments"]] for t in trace["executed"]]
    citations = [s["chunk_id"] for s in x["sources"]]
    checks = dict(
        status=x["status"] == c["status"],
        sequence_and_args=tools == expected_calls(c, day),
        rows=rows_match(c["rows"], x["rows"]),
        citations=citations == ([] if src == "-" else [SOURCES[src]]),
    )
    if src != "-":
        checks["valid_on_day"] = (
            x["as_of"][:10] == day
            and len(x["sources"]) == 1
            and all(
                d["effective_from"] <= day < (d["effective_to"] or "9999-12-31")
                for d in x["sources"]
            )
        )
    if c["status"] != "ok":
        checks["abstention"] = checks["status"] and not citations and not x["rows"]
    if c["phrase"] != "-":
        checks["phrase"] = c["phrase"] in x["answer"]
    if prior:
        checks["context"] = (
            prior["status"] == "ok"
            and bool(prior["conversation_id"])
            and x["conversation_id"] == prior["conversation_id"]
            and x["turn"] == (2 if c["status"] == "ok" else 1)
        )
    return {
        "id": c["id"],
        "group": GROUPS[c["id"][0]],
        "split": c["split"],
        "pass": all(checks.values()),
        "checks": checks,
        "prior_status": prior and prior["status"],
        "status": x["status"],
        "calls": tools,
        "sources": citations,
        "answer": x["answer"],
        "rows": [
            {
                k: r[k]
                for k in ("sku", "store_id", "available", "sold_units", "suggested_qty", "status")
                if k in r
            }
            for r in x["rows"]
        ],
        "ms": trace["ms"],
        "tool_ms": [[t["name"], t["ms"]] for t in trace["executed"]],
        "replans": sum(s["event"] == "replan" for s in trace["steps"]),
    }


def run(dev=False):
    with (
        tempfile.TemporaryDirectory() as d,
        patch.dict(
            os.environ,
            dict(
                LLM_MODE="mock",
                LARK_DELIVERY_MODE="mock",
                MEMORY_DB=d + "/mem.sqlite",
                REPORT_DB=d + "/reports.sqlite",
            ),
        ),
        TestClient(app) as api,
    ):
        results = [exercise(api, c) for c in labels() if not dev or c["split"] == "dev"]
    scores = defaultdict(list)
    durations = defaultdict(list)
    for r in results:
        for key in (r["split"], r["group"]):
            scores[key].append(r["pass"])
        for k, v in r["checks"].items():
            scores[k].append(v)
        durations["chat"].append(r["ms"])
        for name, ms in r["tool_ms"]:
            durations[name].append(ms)
    summary = dict(
        revision=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        fixture_sha256=hashlib.sha256(DATA.read_bytes()).hexdigest(),
        planner="deterministic-mock",
        load="One sequential FastAPI TestClient, MCP stdio, PostgreSQL 16 and Qdrant. Timing excludes context setup turns.",
        total=len(results),
        passed=sum(r["pass"] for r in results),
        scores={k: f"{sum(v)}/{len(v)}" for k, v in scores.items()},
        failed=[r["id"] for r in results if not r["pass"]],
        ms={k: timing(v) for k, v in durations.items()},
        replans=sum(r["replans"] for r in results),
        cost="N/A",
    )
    print(json.dumps(summary))
    dest = Path("runtime/dialogs-dev.json" if dev else "evaluations/dialogs.json")
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(dict(**summary, cases=results), ensure_ascii=False, indent=2) + "\n")
    if summary["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--development", action="store_true")
    run(parser.parse_args().development)
