"""Compare retrieval over the same eligible corpus. No label-based reranking."""

import json
from datetime import date
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from backend.app.rag import dense_search, documents, encode, valid
from backend.app.ranking import bm25, hybrid

cases = [
    ("2026-06-15", "Quy định nhập hàng theo lô", "SOP-INV-01:v1:3"),
    ("2026-05-31", "Quy định nhập hàng theo lô", "SOP-INV-01:v0:3"),
    ("2026-06-01", "Cửa hàng phải nhập hàng theo lô bao nhiêu sản phẩm?", "SOP-INV-01:v1:3"),
    ("2026-06-15", "BAG-BLK cần bổ sung bao nhiêu chiếc mỗi lô?", "SOP-INV-01:v1:3"),
    ("2026-06-15", "SOP-INV-01 mục 3", "SOP-INV-01:v1:3"),
    ("2026-06-15", "Quy trình kiểm đếm trước khi ký nhận là gì?", "SOP-REC-03:v1:1"),
    ("2026-06-15", "Giao nhầm hàng thì cần đối chiếu phiếu nào?", "SOP-REC-03:v1:1"),
    ("2026-06-15", "Đổi túi còn nguyên tem cần hóa đơn không?", "SOP-RET-02:v1:2"),
    ("2026-06-15", "Khách muốn đổi trả hàng sau 14 ngày", "SOP-RET-02:v1:2"),
    ("2026-06-15", "Có được hoàn tiền nếu mua túi tháng trước?", "SOP-RET-02:v1:2"),
    ("2026-06-15", "How many items in each replenishment pack?", "SOP-INV-01:v1:3"),
    ("2026-06-15", "Thời gian chờ hàng và lượng dự phòng", "SOP-INV-01:v1:3"),
]


def timed(fn):
    start = perf_counter()
    result = fn()
    return result, (perf_counter() - start) * 1000


def run():
    source = documents()
    records = []
    encode("warmup")
    for day, query, label in cases:
        docs = [d for d in source.values() if valid(d, day)]
        dense, dt = timed(lambda: dense_search(query, date.fromisoformat(day)))  # noqa: B023
        bm, bt = timed(lambda: bm25(query, docs))  # noqa: B023
        combined, ct = timed(lambda: hybrid(query, dense))  # noqa: B023
        observation = dict(day=day, query=query, gold=label)
        for k, rows, ms in (("dense", dense, dt), ("bm25", bm, bt), ("hybrid", combined, dt + ct)):
            assert {r["chunk_id"] for r in rows} == {d["chunk_id"] for d in docs}
            rank = [r["chunk_id"] for r in rows].index(label) + 1
            observation[k] = dict(rank=rank, top=rows[0]["chunk_id"], ms=round(ms, 3))
        records.append(observation)
    report = {}
    for k in ("dense", "bm25", "hybrid"):
        ranks = [r[k]["rank"] for r in records]
        report[k] = dict(
            top1=ranks.count(1),
            recall_at_1=round(ranks.count(1) / len(ranks), 3),
            mrr_at_3=round(mean(1 / r for r in ranks), 3),
            median_ms=round(median(r[k]["ms"] for r in records), 3),
        )
    unrestricted = [d for d in source.values() if d["access"] == "store"]
    # Offline ablation only. Never feed mixed versions to the application.
    temp = []
    for day, query, label in cases[:2]:
        unfiltered = bm25(query, unrestricted)
        temp.append(
            {
                "day": day,
                "expected": label,
                "without_date": unfiltered[0]["chunk_id"],
                "with_date": bm25(query, [d for d in unrestricted if valid(d, day)])[0]["chunk_id"],
            }
        )
    result = {
        "n": len(records),
        "cost": "local CPU, no external inference",
        "weights": {"dense": 1, "bm25": 2.25, "rrf_k": 60},
        "scores": report,
        "no_date_ablation": temp,
        "cases": records,
    }
    Path("evaluations/retrieval.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )
    print(report, temp)


if __name__ == "__main__":
    run()
