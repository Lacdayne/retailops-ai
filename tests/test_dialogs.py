import pytest

from backend.app import planner, strategy
from scripts.dialogs import labels, rows_match


@pytest.mark.parametrize(
    "stamp,want",
    [("31/5/2026", "2026-05-31"), ("1/6/2026", "2026-06-01"), ("2026-06-15", "2026-06-15")],
)
def test_calendar(stamp, want):
    question = f"Quy định đóng lô ngày {stamp}?"
    assert planner.route(question, "analyst") == ("policy", None)
    (call,) = planner.planned("policy", None, question)
    assert call.arguments["as_of"] == want + "T00:00:00+07:00"


@pytest.mark.parametrize(
    "value,expected",
    [
        ("31/5", "clarify"),
        ("2026-02-29", "unsupported"),
        ("2026-05-31 và 2026-06-01", "clarify"),
        ("2024-11-30", "unsupported"),
        ("hôm qua", "clarify"),
        ("30/5/26", "clarify"),
    ],
)
def test_unresolved_date(value, expected):
    assert planner.route("Quy định theo lô " + value, "manager")[0] == expected


@pytest.mark.parametrize(
    "spec", ["11,5", "11.50", "-1", "10 hoặc nếu khả dụng dưới 4", "11 hoặc 13"]
)
def test_unclear_threshold(spec):
    assert (
        strategy.goal(f"HN01 nếu khả dụng dưới {spec} thì nên nhập bao nhiêu BAG-BLK?", "manager")[
            "intent"
        ]
        == "clarify"
    )


def test_rows_and_splits():
    fixtures = labels()
    assert len({x["id"] for x in fixtures}) == len(fixtures) == 60
    assert sum(x["split"] == "hold" for x in fixtures) == 16
    assert not rows_match(
        "HAT-GRY:na", [dict(store_id="HN01", sku="HAT-GRY", status="needs_review")]
    )
    assert not rows_match("BAG-RED:12", [dict(store_id="HCM01", sku="BAG-RED", suggested_qty=12)])
