"""A bounded graph. Credentials and live MCP sessions stay outside graph state."""

import re
import time
from typing import TypedDict

from langgraph.graph import END, StateGraph
from langgraph.graph import START as ENTER

from . import planner, strategy
from .rag import trusted, valid, verify_policy
from .rules import report
from .settings import AS_OF, STORE
from .tools import DOCS, NAMES, SALES, STOCK, TemporaryReadError, invoke


class AgentState(TypedDict, total=False):
    request_id: str
    session_id: str
    intent: str
    store_id: str
    as_of: str
    sku: str | None
    text: str
    plan: list
    evidence: dict
    trace: dict
    result: dict
    error: str
    remaining: int
    threshold: int | None
    pair: list[str]
    attempts: int
    corrections: int
    feedback: str
    observations: list[dict]
    repair: dict


def bilingual(text, vi, en):
    return (
        en
        if re.search(
            r"\b(how|what|which|sales|policy|in stock|stockout|available|risk|show|is|give|please|place|send)\b",
            text.lower(),
        )
        and not re.search("[à-ỹ]", text)
        else vi
    )


def stop(text, status):
    phrases = {
        "denied": (
            "Yêu cầu vượt quyền. Không thực hiện thao tác ghi hoặc gửi tin.",
            "Access denied. No writes or messages.",
        ),
        "clarify": (
            "Vui lòng nêu cửa hàng và mã SKU đầy đủ, hoặc chọn tất cả SKU.",
            "Specify a store and an exact SKU or all variants.",
        ),
        "unsupported": (
            "Chưa đủ căn cứ trong tài liệu hoặc ngoài kỳ dữ liệu mẫu.",
            "Insufficient evidence or unsupported reporting period.",
        ),
        "unavailable": (
            "Thiếu dữ liệu đã xác minh. Đã dừng trước khi đưa ra số lượng.",
            "Required evidence could not be verified. No quantities issued.",
        ),
    }
    if status == "clarify" and re.search(r"\b(?:if|nếu)\b", text, re.I):
        phrases["clarify"] = (
            "Vui lòng chọn một SKU và một ngưỡng tồn khả dụng là số nguyên không âm.",
            "Specify one SKU and one non-negative whole-unit threshold.",
        )
    elif status == "clarify" and planner.policy_time(text)[0] == "clarify":
        phrases["clarify"] = (
            "Vui lòng nêu một ngày áp dụng quy định theo dạng ngày/tháng/năm.",
            "Specify a single policy date including day, month and year.",
        )
    return {
        "status": status,
        "answer": bilingual(text, *phrases[status]),
        "rows": [],
        "sources": [],
    }


def citation(doc):
    return {
        k: doc[k]
        for k in (
            "chunk_id",
            "document_id",
            "section",
            "version",
            "text",
            "path",
            "effective_from",
            "effective_to",
        )
    }


def render(state):
    text = state["text"]
    mode = state["intent"]
    evidence = state["evidence"]
    docs = evidence.get(DOCS, [])
    if mode == "policy":
        q = text.casefold()
        if re.search(r"đổi hàng|hoàn tiền|đổi trả|trả hàng|return|refund", q):
            key = "SOP-RET-02"
        elif re.search(r"nhận hàng|kiểm đếm|receiv", q):
            key = "SOP-REC-03"
        elif re.search(
            r"theo lô|mỗi lô|đóng lô|nhập hàng|bổ sung|sop-inv|pack size|replenish|batch size|lead time",
            q,
        ):
            key = "SOP-INV-01"
        else:
            return stop(text, "unsupported")
        day = state["as_of"][:10]
        candidates = [d for d in docs if d["document_id"] == key and valid(d, day)]
        if len(candidates) != 1 or not trusted(candidates[0]):
            return stop(text, "unsupported")
        doc = candidates[0]
        if key == "SOP-INV-01":
            if day >= "2026-06-01":
                verify_policy(docs)
            pack = {"v0": 6, "v1": 4}[doc["version"]]
            answer = bilingual(
                text,
                f"Mỗi lô gồm {pack} sản phẩm. Thời gian chờ hàng là 3 ngày.",
                f"Each pack contains {pack} units. Lead time is 3 days.",
            )
        else:
            answer = bilingual(
                text,
                doc["text"].split("\n", 1)[-1],
                "Exchanges within 14 days require intact tags and a receipt."
                if key == "SOP-RET-02"
                else "Match packages to the delivery note, count each SKU and report discrepancies before signing.",
            )
        return dict(status="ok", answer=answer, rows=[], sources=[citation(doc)])
    if mode == "facts":
        sales = evidence[SALES]
        stock = evidence[STOCK]
        from .settings import SKUS

        expected = set(state.get("pair", [])) or ({state["sku"]} if state["sku"] else set(SKUS))
        pair = {i["sku"]: i for i in stock}
        if (
            set(pair) != expected
            or len(stock) != len(expected)
            or {i["sku"] for i in sales} != expected
            or len(sales) != len(expected)
        ):
            raise ValueError("incomplete")
        rows = []
        for item in sales:
            i = pair[item["sku"]]
            if item["store_id"] != STORE or i["store_id"] != STORE:
                raise ValueError("wrong scope")
            from datetime import datetime

            exact = i["captured_at"] and datetime.fromisoformat(i["captured_at"]) == AS_OF
            ok = exact and i["on_hand"] >= i["reserved"] >= 0
            available = i["on_hand"] - i["reserved"] if ok else None
            rows.append(
                dict(
                    store_id=STORE,
                    sku=i["sku"],
                    sold_units=item["sold_units"] if item["complete"] else None,
                    on_hand=i["on_hand"],
                    reserved=i["reserved"],
                    available=available,
                    status="ok"
                    if ok and item["complete"] and item["sold_units"] is not None
                    else "needs_review",
                )
            )
        if len(rows) == 1 and rows[0]["status"] == "ok":
            r = rows[0]
            answer = bilingual(
                text,
                f"{r['sku']} đã bán {r['sold_units']} sản phẩm trong 14 ngày. Còn {r['available']} sản phẩm khả dụng.",
                f"{r['sku']} sold {r['sold_units']} units in 14 days. {r['available']} units available.",
            )
        else:
            answer = bilingual(
                text,
                "Số bán và tồn kho tại HN01. Ô trống cần kiểm tra.",
                "Sales and stock at HN01. Review blank fields.",
            )
        return dict(status="ok", answer=answer, rows=rows, sources=[])
    policy = verify_policy(docs)
    only = bool(re.search("nguy cơ|sắp hết|stockout|risk", text.casefold()))
    rows = (
        strategy.compare_rows(state)
        if state.get("pair")
        else report(evidence[SALES], evidence[STOCK], state["sku"], risk_only=only)
    )
    count = sum(bool(i["at_risk"]) for i in rows)
    review = sum(i["status"] == "needs_review" for i in rows)
    answer = bilingual(
        text,
        f"HN01 có {count} SKU có nguy cơ hết hàng trong 7 ngày và {review} SKU cần kiểm tra. Chỉ xem trước, chưa tạo đơn hay gửi báo cáo.",
        f"HN01 has {count} variants at risk within 7 days and {review} to review. Preview only. No order or report sent.",
    )
    if state.get("pair") or state.get("sku"):
        for row in rows:
            qty = row["suggested_qty"]
            if qty is None:
                detail = bilingual(text, "cần kiểm tra", "needs review")
            else:
                detail = bilingual(text, f"đề xuất nhập {qty} sản phẩm", f"reorder {qty} units")
            answer += f" {row['sku']} · {detail}."
    return dict(status="ok", answer=answer, rows=rows, sources=[citation(policy)])


def correction(s, reason):
    s["trace"]["steps"].append({"event": "replan", "reason": reason})
    if s["corrections"] >= 1:
        raise ValueError("correction_budget")
    return {"feedback": reason, "corrections": s["corrections"] + 1, "plan": []}


def graph(session, tools, role, mode):
    def classify(s):
        goal = strategy.goal(s["text"], role)
        intent = goal["intent"]
        if intent in ("denied", "clarify", "unsupported"):
            return {"intent": intent, "result": stop(s["text"], intent)}
        s["trace"]["steps"].append(
            {
                "event": "goal",
                "intent": intent,
                "pair": goal["pair"],
                "threshold": goal["threshold"],
            }
        )
        return dict(
            **goal,
            store_id=STORE if intent != "policy" else "",
            remaining=4,
            attempts=0,
            corrections=0,
            evidence={},
            observations=[],
            feedback="",
        )

    async def plan(s):
        if s["attempts"] >= 4 or not s["remaining"]:
            raise ValueError("step_budget")
        actions = strategy.remaining(s)
        allowed = {c.name: c for c in actions}
        trace = s["trace"]
        context = dict(
            intent=s["intent"],
            comparison=s["pair"],
            condition=s["threshold"],
            observations=s["observations"],
            correction=s["feedback"],
            allowed=[c.model_dump() for c in actions],
        )
        start = time.monotonic()
        if mode == "gemini":
            calls = await planner.propose(s["text"], {k: tools[k] for k in allowed}, trace, context)
        else:
            calls = actions[:1]
        trace["steps"].append(
            {
                "event": "plan",
                "round": s["attempts"] + 1,
                "choices": list(allowed),
                "selected": calls[0].name if calls and calls[0].name in NAMES else "unknown",
                "ms": round(1000 * (time.monotonic() - start), 1),
            }
        )
        for c in calls[:4]:
            trace["proposed"].append(
                {
                    "name": c.name if c.name in NAMES else "unknown",
                    "arguments": {
                        k: v
                        for k, v in c.arguments.items()
                        if k in ("store_id", "sku", "start_date", "end_date", "as_of")
                        and c.name in allowed
                        and allowed[c.name].arguments.get(k) == v
                    },
                }
            )
        # Execution is serial. Every candidate in an overfilled response is checked.
        if any(
            c.name not in allowed
            or c.arguments.get("store_id", STORE) != STORE
            or c.arguments.keys() - allowed[c.name].arguments.keys() - {"sku"}
            or c.arguments.get("sku") not in (None, "", allowed[c.name].arguments.get("sku"))
            for c in calls
        ):
            raise PermissionError("forbidden_proposal")
        try:
            if not calls or len(calls) > len(actions) or len({c.name for c in calls}) != len(calls):
                raise ValueError
            for c in calls:
                planner.validate([c], [allowed[c.name]])
        except (ValueError, TypeError):
            return dict(**correction(s, "invalid_arguments"), attempts=s["attempts"] + 1)
        chosen = allowed[calls[0].name]
        return dict(
            plan=[chosen],
            feedback="",
            attempts=s["attempts"] + 1,
            as_of=chosen.arguments.get("as_of", s["as_of"]),
        )

    async def collect(s):
        c = s["plan"][0]
        trace = s["trace"]
        try:
            rows = await invoke(session, c, trace["executed"])
        except (TimeoutError, ConnectionError, TemporaryReadError):
            if s["corrections"]:
                raise
            return dict(**correction(s, "read_timeout:" + c.name), remaining=s["remaining"] - 1)
        missing = strategy.recoverable_gap(s, c.name, rows)
        if missing:
            trace["steps"].append(
                {"event": "gap", "tool": c.name, "rows": len(rows), "sku": missing}
            )
            return dict(
                **correction(s, "missing_sku:" + missing),
                remaining=s["remaining"] - 1,
                repair={"tool": c.name, "sku": missing, "partial": rows},
            )
        if s.get("repair"):
            # Never patch a duplicate, stale or cross-store response. Revalidate the full result.
            if len(rows) != 1 or rows[0]["sku"] != s["repair"]["sku"]:
                raise ValueError("repair_mismatch")
            rows = s["repair"]["partial"] + rows
        rows = strategy.check_rows(s, c.name, rows)
        evidence = {**s["evidence"], c.name: rows}
        observation = strategy.observation(c.name, rows)
        trace["steps"].append({"event": "observe", "tool": c.name, "rows": len(rows)})
        return dict(
            evidence=evidence,
            repair={},
            observations=[*s["observations"], observation],
            remaining=s["remaining"] - 1,
            feedback="",
        )

    def assess(s):
        trace = s["trace"]
        if s["feedback"]:
            return {}
        if s["threshold"] is not None and STOCK in s["evidence"] and len(s["evidence"]) == 1:
            units = strategy.available(s["evidence"][STOCK][0])
            if units is None:
                return {"result": stop(s["text"], "unavailable")}
            triggered = units < s["threshold"]
            trace["steps"].append(
                {
                    "event": "condition",
                    "available": units,
                    "below": s["threshold"],
                    "met": triggered,
                }
            )
            if not triggered:
                msg = bilingual(
                    s["text"],
                    f"{s['sku']} còn {units} sản phẩm khả dụng, chưa dưới ngưỡng {s['threshold']}. Đã dừng, chưa đề xuất nhập.",
                    f"{s['sku']} has {units} available units. Threshold {s['threshold']} not crossed. No order suggested.",
                )
                return {"result": dict(status="ok", answer=msg, rows=[], sources=[])}
        if not strategy.remaining(s):
            return {"result": render(s)}
        return {}

    builder = StateGraph(AgentState)
    for name, fn in [("route", classify), ("plan", plan), ("read", collect), ("assess", assess)]:
        builder.add_node(name, fn)
    builder.add_edge(ENTER, "route")
    builder.add_conditional_edges("route", lambda s: END if "result" in s else "plan")
    builder.add_conditional_edges("plan", lambda s: "read" if s["plan"] else "plan")
    builder.add_edge("read", "assess")
    builder.add_conditional_edges("assess", lambda s: END if "result" in s else "plan")
    return builder.compile()
