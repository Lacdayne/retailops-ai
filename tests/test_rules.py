from datetime import timedelta

import pytest

from backend.app.rules import Policy, report
from backend.app.rules import calculate_replenishment as calc
from backend.app.settings import AS_OF, START


@pytest.mark.parametrize(
    "sold,stock,held,cover,risk,qty,status",
    [
        (28, 14, 3, 5.5, True, 12, "ok"),
        (28, 14, 0, 7, True, 8, "ok"),
        (28, 16, 0, 8, False, 8, "ok"),
        (28, 23, 0, 11.5, False, 0, "ok"),
        (0, 5, 0, None, False, 0, "no_sales"),
        (0, 0, 0, None, None, None, "needs_review"),
        (28, 0, 0, 0, True, 24, "ok"),
        (15, 5, 0, 4.667, True, 8, "ok"),
    ],
    ids=["T01", "T02", "T03", "T04", "T05", "T06", "T07", "T01b"],
)
def test_quantity(sold, stock, held, cover, risk, qty, status):
    r = calc(sold, stock, held)
    assert (r["days_cover"], r["at_risk"], r["suggested_qty"], r["status"]) == (
        cover,
        risk,
        qty,
        status,
    )
    assert r["urgent"] == (cover is not None and cover < 3)


@pytest.mark.parametrize(
    "args", [(0, 0, 1), (-1, 8, 1), (1, -1, 0), (1, 8, -1), (True, 3, 2), (1.5, 2, 1), (None, 1, 0)]
)
def test_invalid_counts(args):
    assert calc(*args)["suggested_qty"] is None


@pytest.mark.parametrize("flag", ["complete", "listed", "exact"])
def test_T08(flag):
    assert calc(28, 14, 3, **{flag: False})["status"] == "needs_review"


@pytest.mark.parametrize(
    "field", ["lookback_days", "risk_days", "review_days", "pack_size", "lead_time_days"]
)
def test_invalid_policy(field):
    with pytest.raises(ValueError):
        Policy(**{field: 0})


def test_invalid_page():
    r = {
        "store_id": "HN01",
        "sku": "BAG-BLK",
        "sold_units": 28,
        "complete": True,
        "listed": START.date(),
    }
    s = {**r, "on_hand": 14, "reserved": 3, "captured_at": AS_OF - timedelta(seconds=1)}
    assert report([r], [s], "BAG-BLK")[0]["reason"] == "missing_snapshot"
    for rows in [[r, r], [dict(r, store_id="HCM01")], []]:
        with pytest.raises(ValueError):
            report(rows, [s], "BAG-BLK")
    with pytest.raises(ValueError):
        report([r], [s])
