import psycopg
import pytest

from backend.app.rules import report
from backend.app.store import connect, read

pytestmark = pytest.mark.integration


def test_T09_and_isolation():
    sales, stock = read("sales", "HN01"), read("stock", "HN01")
    rows = report(sales, stock)
    assert len(rows) == 8
    bag = next(x for x in rows if x["sku"] == "BAG-BLK")
    assert (bag["sold_units"], bag["on_hand"], bag["reserved"], bag["suggested_qty"]) == (
        28,
        14,
        3,
        12,
    )
    assert next(x for x in rows if x["sku"] == "HAT-GRY")["reason"] == "new_listing"
    assert next(x for x in rows if x["sku"] == "CAP-BLU")["status"] == "no_sales"
    stock[0]["on_hand"] = 99
    other = report(sales, stock)
    assert [x for x in rows if x["sku"] != "BAG-BLK"] == [x for x in other if x["sku"] != "BAG-BLK"]


def test_access_is_read_only():
    with connect() as c:
        assert c.execute("SELECT DISTINCT store_id FROM v_orders").fetchall() == [
            {"store_id": "HN01"}
        ]
    for stmt in [
        "DELETE FROM v_inventory",
        "SELECT * FROM orders",
        "UPDATE inventory_snapshots SET on_hand=999",
    ]:
        with (
            pytest.raises(
                (psycopg.errors.InsufficientPrivilege, psycopg.errors.ReadOnlySqlTransaction)
            ),
            connect() as c,
        ):
            c.execute(stmt)
    with pytest.raises(PermissionError):
        read("sales", "HCM01")
    with pytest.raises(ValueError):
        read("sales", "HN01", "bad'")


def test_partial_refunds():
    from scripts.weekly import summary

    w1, w2 = summary()
    # 2.8M bags, 2.8M red, 8.4M belts, 9M wallets, 14.7M white minus line discount.
    assert w1["sales_vnd"] + w2["sales_vnd"] == 37_700_000 - 10_000
    assert w1["refunded_units"] == 1 and w1["refund_vnd"] == 95_000
    assert w2["refund_vnd"] == 0
    assert w1["net_vnd"] + w2["net_vnd"] == 37_595_000
    assert w1["orders"] == w2["orders"] == 35
