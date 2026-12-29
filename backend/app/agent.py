"""A bounded graph. Credentials and live MCP sessions stay outside graph state."""

import re
from typing import TypedDict

from langgraph.graph import END, StateGraph
from langgraph.graph import START as ENTER

from . import planner
from .rag import trusted, valid, verify_policy
from .rules import report
from .settings import AS_OF, STORE
from .tools import DOCS, NAMES, SALES, STOCK, invoke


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

        expected = {state["sku"]} if state["sku"] else set(SKUS)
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
    rows = report(evidence[SALES], evidence[STOCK], state["sku"], risk_only=only)
    count = sum(bool(i["at_risk"]) for i in rows)
    review = sum(i["status"] == "needs_review" for i in rows)
    answer = bilingual(
        text,
        f"HN01 có {count} SKU có nguy cơ hết hàng trong 7 ngày và {review} SKU cần kiểm tra. Chỉ xem trước, chưa tạo đơn hay gửi báo cáo.",
        f"HN01 has {count} variants at risk within 7 days and {review} to review. Preview only. No order or report sent.",
    )
    return dict(status="ok", answer=answer, rows=rows, sources=[citation(policy)])


def graph(session, tools, role, mode):
    def classify(s):
        intent, sku = planner.route(s["text"], role)
        if intent in ("denied", "clarify", "unsupported"):
            return {"intent": intent, "result": stop(s["text"], intent)}
        return dict(
            intent=intent, sku=sku, store_id=STORE if intent != "policy" else "", remaining=3
        )

    async def plan(s):
        required = planner.planned(s["intent"], s["sku"], s["text"])
        trace = s["trace"]
        if mode == "gemini":
            calls = await planner.propose(s["text"], tools, trace)
        else:
            calls = required
        trace["proposed"] = [
            {
                "name": c.name if c.name in NAMES else "unknown",
                "arguments": {
                    k: v
                    for k, v in c.arguments.items()
                    if k in ("store_id", "sku", "start_date", "end_date", "as_of")
                    and v in [r.arguments.get(k) for r in required]
                },
            }
            for c in calls[:4]
        ]
        steps = planner.validate(calls, required)
        return dict(
            plan=steps, trace=trace, as_of=steps[0].arguments.get("as_of", AS_OF.isoformat())
        )

    async def collect(s):
        if len(s["plan"]) > s["remaining"]:
            raise ValueError("tool_budget")
        evidence = {}
        for c in s["plan"]:
            evidence[c.name] = await invoke(session, c, s["trace"]["executed"])
        return {
            "evidence": evidence,
            "trace": s["trace"],
            "remaining": s["remaining"] - len(evidence),
        }

    def finish(s):
        return {"result": render(s)}

    builder = StateGraph(AgentState)
    for name, fn in [("route", classify), ("plan", plan), ("collect", collect), ("render", finish)]:
        builder.add_node(name, fn)
    builder.add_edge(ENTER, "route")
    builder.add_conditional_edges("route", lambda s: END if "result" in s else "plan")
    builder.add_edge("plan", "collect")
    builder.add_edge("collect", "render")
    builder.add_edge("render", END)
    return builder.compile()
