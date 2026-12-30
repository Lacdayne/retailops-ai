"""Goal decomposition and observation checks shared by the graph and both planners."""

import re
from datetime import datetime
from fractions import Fraction

from . import planner
from .rules import report
from .settings import AS_OF, SKUS, STORE
from .tools import DOCS, SALES, STOCK, expected


def goal(text, role):
    q = text.casefold()
    codes = list(dict.fromkeys(re.findall(r"\b[A-Z]{2,8}-[A-Z0-9]{2,9}\b", text.upper())))
    pair = []
    normalized = text
    if len(codes) == 2 and set(codes) <= set(SKUS) and re.search(r"so sánh|compare|đối chiếu", q):
        pair = codes
        normalized = re.sub(re.escape(codes[1]), "", text, flags=re.I)
        if not re.search("đề xuất|nhập|nguy cơ|risk|reorder|replenish", q):
            normalized += " sales"
    intent, sku = planner.route(normalized, role)
    if pair and intent in ("risk", "facts"):
        sku = None
    else:
        pair = []
    condition = re.search(
        r"(?:nếu|if)\s+(?:(?:tồn|hàng|số lượng)\s+)?(?:khả dụng|available(?: stock)?)\s+(?:dưới|ít hơn|is below|below|<)\s*(\d{1,5})\b(?![.,]\s*\d)",
        q,
    )
    if re.search(r"\b(nếu|if)\b", q) and intent in ("risk", "facts"):
        if (
            not condition
            or intent != "risk"
            or not sku
            or len(re.findall(r"\b(?:nếu|if)\b", q)) != 1
            or re.search(r"\b(?:hoặc|hay là|or|and|và)\b[^?!]*\d", q[condition.end() :])
        ):
            return {"intent": "clarify"}
    return dict(
        intent=intent, sku=sku, pair=pair, threshold=int(condition[1]) if condition else None
    )


def remaining(s):
    if s.get("repair"):
        return expected([s["repair"]["tool"]], s["repair"]["sku"])
    tasks = planner.planned(s["intent"], s["sku"], s["text"])
    # For an explicit condition, test the predicate before accessing more sources.
    if s.get("threshold") is not None and STOCK not in s["evidence"]:
        return [c for c in tasks if c.name == STOCK]
    return [c for c in tasks if c.name not in s["evidence"]]


def recoverable_gap(s, name, rows):
    if name not in (SALES, STOCK) or s["sku"] or s.get("repair") or s["corrections"]:
        return None
    codes = {r["sku"] for r in rows}
    if (
        len(rows) == len(codes) == len(SKUS) - 1
        and codes < set(SKUS)
        and all(r["store_id"] == STORE for r in rows)
    ):
        return (set(SKUS) - codes).pop()
    return None


def check_rows(s, name, rows):
    if name == DOCS:
        return rows
    scope = {s["sku"]} if s["sku"] else set(SKUS)
    if (
        len(rows) != len(scope)
        or {r["sku"] for r in rows} != scope
        or any(r["store_id"] != STORE for r in rows)
    ):
        raise ValueError("mixed_or_truncated")
    if s.get("pair"):
        return [r for r in rows if r["sku"] in s["pair"]]
    return rows


def available(row):
    if (
        not row.get("captured_at")
        or datetime.fromisoformat(row["captured_at"]) != AS_OF
        or type(row.get("on_hand")) is not int
        or type(row.get("reserved")) is not int
        or not row["on_hand"] >= row["reserved"] >= 0
    ):
        return None
    return row["on_hand"] - row["reserved"]


def observation(name, rows):
    if name == DOCS:
        return {"source": name, "sections": len(rows)}
    return {
        "source": name,
        "values": {
            r["sku"]: (r["sold_units"] if r["complete"] else None)
            if name == SALES
            else available(r)
            for r in rows
        },
    }


def compare_rows(state):
    result = []
    for sku in state["pair"]:
        sales, stock = (
            [r for r in state["evidence"][n] if r["sku"] == sku] for n in (SALES, STOCK)
        )
        result.extend(report(sales, stock, sku))
    return sorted(
        result,
        key=lambda r: (
            r["days_cover"] is None,
            Fraction(r["available"], r["sold_units"]) if r["days_cover"] is not None else 0,
            r["sku"],
        ),
    )
