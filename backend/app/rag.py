import hashlib
import json
import re
import uuid
from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime
from qdrant_client import QdrantClient
from qdrant_client import models as q
from tokenizers import Tokenizer

from .ranking import hybrid
from .rules import POLICY
from .settings import AS_OF, QDRANT, SOURCE

DAY = AS_OF.date()
COLLECTION = "retail_sop_v1"
APPROVED = json.loads(Path("data/approved.json").read_text())
NAMESPACE = uuid.UUID("ebc97b5a-7af1-4a09-a980-1238c95735ba")


@lru_cache(maxsize=1)
def resources():
    t = Tokenizer.from_file("models/tokenizer.json")
    t.enable_truncation(max_length=128)
    opts = onnxruntime.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    return t, onnxruntime.InferenceSession(
        "models/model.onnx", sess_options=opts, providers=["CPUExecutionProvider"]
    )


def encode(text):
    tok, model = resources()
    ids = tok.encode(text)
    inputs = {
        k: np.array([v], dtype=np.int64)
        for k, v in [
            ("input_ids", ids.ids),
            ("attention_mask", ids.attention_mask),
            ("token_type_ids", ids.type_ids),
        ]
    }
    hidden = model.run(None, inputs)[0][0]
    pooled = hidden.mean(axis=0)
    return (pooled / np.linalg.norm(pooled)).tolist()


def documents(folder=Path("data/documents")):
    records = {}
    for file in sorted(folder.glob("*.md")):
        raw, body = file.read_text().split("\n", 1)
        meta = json.loads(raw)
        for chunk in re.split(r"(?=^## )", body, flags=re.M):
            if not chunk.strip():
                continue
            section = re.match(r"## (\d+)\.", chunk).group(1)
            key = f"{meta['document_id']}:{meta['version']}:{section}"
            if key in records:
                raise ValueError("duplicate_section")
            records[key] = {
                **meta,
                "chunk_id": key,
                "path": str(file),
                "section": section,
                "text": chunk.strip(),
                "start_day": date.fromisoformat(meta["effective_from"]).toordinal(),
                "end_day": date.fromisoformat(meta["effective_to"] or "9999-12-31").toordinal(),
            }
    return records


@lru_cache(maxsize=1)
def client():
    return QdrantClient(url=QDRANT, timeout=5, check_compatibility=False, trust_env=False)


def ingest(db, docs):
    if not db.collection_exists(COLLECTION):
        db.create_collection(
            COLLECTION, vectors_config=q.VectorParams(size=384, distance=q.Distance.COSINE)
        )
    points = [
        q.PointStruct(
            id=str(uuid.uuid5(NAMESPACE, k)), vector=encode(record["text"]), payload=record
        )
        for k, record in docs.items()
    ]
    if points:
        db.upsert(COLLECTION, points, wait=True)
    current = {p.id for p in points}
    page = None
    stale = []
    while True:
        records, page = db.scroll(COLLECTION, offset=page, limit=100, with_payload=False)
        stale.extend(p.id for p in records if p.id not in current)
        if page is None:
            break
    if stale:
        db.delete(COLLECTION, points_selector=q.PointIdsList(points=stale), wait=True)
    return len(points)


def valid(d, day):
    return (
        d.get("access") == "store"
        and d["effective_from"] <= day
        and (d["effective_to"] is None or day < d["effective_to"])
    )


def signature(d):
    fields = (
        "document_id",
        "version",
        "section",
        "chunk_id",
        "path",
        "access",
        "effective_from",
        "effective_to",
        "text",
        "start_day",
        "end_day",
    )
    content = json.dumps([d.get(k) for k in fields], ensure_ascii=False)
    return hashlib.sha256(content.encode()).hexdigest()


def trusted(d):
    key = f"{d['document_id']}:{d['version']}:{d['section']}"
    return d["chunk_id"] == key and APPROVED.get(key) == signature(d)


def dense_search(query, as_of=DAY, db=None):
    day = as_of.toordinal()
    permitted = q.Filter(
        must=[
            q.FieldCondition(key="access", match=q.MatchValue(value="store")),
            q.FieldCondition(key="start_day", range=q.Range(lte=day)),
            q.FieldCondition(key="end_day", range=q.Range(gt=day)),
        ]
    )
    # Bounded policy corpus. Fetch all eligible sections to detect conflicting versions.
    points = (
        (db or client())
        .query_points(COLLECTION, query=encode(query), query_filter=permitted, limit=51)
        .points
    )
    if len(points) > 50:
        raise ValueError("policy_page_truncated")
    return [
        dict(p.payload, score=round(p.score, 5))
        for p in points
        if valid(p.payload, as_of.isoformat())
    ]


def verify_policy(evidence):
    matches = [
        d
        for d in evidence
        if d["document_id"] == "SOP-INV-01"
        and d["section"] == "3"
        and valid(d, AS_OF.date().isoformat())
    ]
    if len(matches) != 1:
        raise ValueError("policy_missing_or_ambiguous")
    source = matches[0]
    if not trusted(source) or source["chunk_id"] != SOURCE:
        raise ValueError("policy_mismatch")
    numbers = list(map(int, re.findall(r"\d+", source["text"].split("\n", 1)[1])))
    if numbers != [
        POLICY.lookback_days,
        POLICY.risk_days,
        POLICY.lead_time_days,
        POLICY.review_days,
        POLICY.safety_units,
        POLICY.pack_size,
    ]:
        raise ValueError("policy_mismatch")
    return source


if __name__ == "__main__":
    print("Indexed", ingest(client(), documents()), "sections")


def retrieve(query, as_of=DAY, db=None):
    return hybrid(query, dense_search(query, as_of, db))
