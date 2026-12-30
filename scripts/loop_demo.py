"""Replay a three-turn conversation on an explicitly selected planner."""

import json
import os
import subprocess
import time
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app


def record():
    mode = os.environ.get("LLM_MODE", "mock")
    records = []
    previous = None
    with TestClient(app) as client:
        for index, question in enumerate(
            [
                "HN01 đã bán bao nhiêu BAG-BLK và còn bao nhiêu khả dụng?",
                "Vậy nếu khả dụng dưới 10 thì nên nhập bao nhiêu?",
                "Thế nếu khả dụng dưới 12 thì nên nhập bao nhiêu?",
                "So sánh BAG-RED và BAG-BLK ở HN01, đề xuất nhập cho từng mã.",
            ]
        ):
            if mode == "gemini" and index in (2, 3):
                time.sleep(61)
            response = (
                client.post(
                    "/api/v1/chat",
                    headers={"Authorization": "Bearer " + os.environ["MANAGER_TOKEN"]},
                    json={"question": question, "conversation_id": previous},
                )
                .raise_for_status()
                .json()
            )
            previous = response.pop("conversation_id")
            trace = response["trace"]
            calls = [c["name"] for c in trace["executed"]]
            ok = (
                response["status"] == "ok"
                and response["turn"] == index + 1
                and len(calls) == [2, 1, 3, 3][index]
            )
            if ok:
                if index == 0:
                    ok = response["rows"][0]["available"] == 11
                if index == 1:
                    ok = (
                        not response["rows"]
                        and "11" in response["answer"]
                        and "sku" in trace["memory_used"]
                    )
                if index == 2:
                    ok = (
                        response["rows"][0]["suggested_qty"] == 12 and "sku" in trace["memory_used"]
                    )
                if index == 3:
                    ok = [r["sku"] for r in response["rows"]] == ["BAG-RED", "BAG-BLK"]
            print(
                index + 1,
                mode,
                ok,
                calls,
                trace.get("http"),
                trace.get("error"),
                trace.get("ms"),
                flush=True,
            )
            records.append(
                dict(id="loop" + str(index + 1), question=question, actual=response, passed=ok)
            )
            destination = Path("runtime", f"loop-{mode}.json")
            destination.parent.mkdir(exist_ok=True)
            destination.write_text(
                json.dumps(
                    dict(
                        mode=mode,
                        revision=subprocess.check_output(
                            ["git", "rev-parse", "HEAD"], text=True
                        ).strip(),
                        cases=records,
                    ),
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n"
            )
            if not ok:
                raise SystemExit(1)


if __name__ == "__main__":
    record()
