"""Run the three demo cases using an authenticated local FastAPI instance."""

import json
import os
import subprocess
import time
from pathlib import Path

import httpx


def run(port):
    with httpx.Client(
        base_url=f"http://127.0.0.1:{port}",
        headers={"Authorization": "Bearer " + os.environ["MANAGER_TOKEN"]},
        timeout=165,
        trust_env=False,
    ) as client:
        mode = client.get("/ready").raise_for_status().json()["mode"]
        observations = []
        for case in json.loads(Path("data/benchmark/demo.json").read_text()):
            if mode == "gemini" and case["id"] == "risk":
                time.sleep(61)
            body = (
                client.post("/api/v1/chat", json={"question": case["question"]})
                .raise_for_status()
                .json()
            )
            body.pop("conversation_id", None)
            trace = body["trace"]
            expected = case["expected"]
            if case["id"] == "policy":
                content = (
                    bool(body["sources"])
                    and body["sources"][0]["chunk_id"] == expected["source"]
                    and "4" in body["answer"]
                )
            else:
                content = any(
                    r["sku"] == "BAG-BLK" and all(r.get(k) == v for k, v in expected.items())
                    for r in body["rows"]
                )
            ok = (
                body["status"] == "ok"
                and content
                and sorted(r["name"] for r in trace["executed"]) == sorted(case["tools"])
            )
            observations.append({**case, "actual": body, "pass": ok})
            print(
                case["id"],
                mode,
                body["status"],
                ok,
                trace.get("http"),
                trace.get("error"),
                trace.get("ms"),
                [r["name"] for r in trace["proposed"]],
                flush=True,
            )
            if mode == "gemini":
                time.sleep(1)
        revision = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
        result = {"version": revision, "mode": mode, "cases": observations}
        path = Path("evaluations") / f"v2-demo-{mode}.json"
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
        if not all(item["pass"] for item in observations):
            raise SystemExit(1)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8410)
    run(p.parse_args().port)
