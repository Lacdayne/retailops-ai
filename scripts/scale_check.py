"""Reconcile the weekly and product SQL over isolated synthetic events.

The generated CTEs shadow the three views for one read-only statement. This avoids
altering any store or changing the MCP role's access to HN01.
"""

import json
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

from backend.app.finance import COLUMNS
from backend.app.settings import START
from backend.app.store import connect

# 14 complete weeks. Include partial refunds crossing a weekly boundary, a refund
# after the cutoff, cancelled purchases, line discounts and multi-line baskets.
START_DAY = START - timedelta(weeks=14)
STORES = ("TEST-A", "TEST-B", "TEST-C")
DAYS = 98
PREFIX = """
WITH v_orders AS (
  SELECT * FROM jsonb_to_recordset(%(orders)s::jsonb)
    AS t(id bigint,store_id text,completed_at timestamptz,status text)
  WHERE status='completed'
), v_items AS (
  SELECT * FROM jsonb_to_recordset(%(items)s::jsonb)
    AS t(order_id bigint,store_id text,sku text,qty int,unit_vnd int,discount_vnd int)
), v_returns AS (
  SELECT * FROM jsonb_to_recordset(%(refunds)s::jsonb)
    AS t(order_id bigint,store_id text,sku text,qty int,refund_vnd int,returned_at timestamptz)
)
"""


def make_fixture():
    orders, items, refunds = [], [], []
    for day in range(DAYS):
        for store in STORES:
            for hour in range(9, 19):
                n = len(orders) + 1
                at = START_DAY + timedelta(days=day, hours=hour)
                status = "cancelled" if n % 17 == 0 else "completed"
                orders.append(
                    dict(
                        id=n,
                        store_id=store,
                        completed_at=at,
                        status=status,
                        customer_id=f"C{n % 601:03d}",
                    )
                )
                for line in range(1 + int(n % 4 == 0)):
                    code = (n * 13 + line) % 100
                    sku = f"P{code:03d}"
                    qty = 1 + n % 3
                    price = (code + 4) * 10000
                    items.append(
                        dict(
                            order_id=n,
                            store_id=store,
                            sku=sku,
                            qty=qty,
                            unit_vnd=price,
                            discount_vnd=3000 if n % 5 == 0 else 0,
                        )
                    )
                    if line == 0 and n % 13 == 0 and status == "completed":
                        refunds.append(
                            dict(
                                order_id=n,
                                store_id=store,
                                sku=sku,
                                qty=1,
                                refund_vnd=price - 3000 if n % 5 == 0 else price,
                                returned_at=at + timedelta(days=6),
                            )
                        )
    return orders, items, refunds


def query(file):
    body = Path("db", file + ".sql").read_text()
    first = next(line for line in body.splitlines() if line.startswith("WITH "))
    return PREFIX + ", " + body[body.index(first) + 5 :]


def run():
    orders, items, refunds = make_fixture()
    index = {o["id"]: o for o in orders}
    products = {i["sku"] for i in items}
    customers = {o["customer_id"] for o in orders}
    assert len(index) == len(orders) == 2940 and len(products) == 100
    assert len({(i["order_id"], i["sku"]) for i in items}) == len(items)
    sold = {(i["order_id"], i["sku"]): i for i in items}
    assert all(index[i["order_id"]]["store_id"] == i["store_id"] for i in items)
    assert all(
        sold[r["order_id"], r["sku"]]["qty"] >= r["qty"]
        and index[r["order_id"]]["status"] == "completed"
        for r in refunds
    )
    # Independent Python event ledger, aggregated on the local event date.
    weekly = defaultdict(lambda: defaultdict(int))
    by_sku = defaultdict(lambda: defaultdict(int))

    def bucket(at):
        return (at - START_DAY).days // 7

    for o in orders:
        if o["status"] == "completed":
            weekly[o["store_id"], bucket(o["completed_at"])]["orders"] += 1
    for i in items:
        o = index[i["order_id"]]
        if o["status"] == "completed":
            store = i["store_id"]
            for row in (weekly[store, bucket(o["completed_at"])], by_sku[store, i["sku"]]):
                row["units"] += i["qty"]
                row["sales_vnd"] += i["unit_vnd"] * i["qty"] - i["discount_vnd"]
    for r in refunds:
        if r["returned_at"] < START:
            store = r["store_id"]
            for row in (weekly[store, bucket(r["returned_at"])], by_sku[store, r["sku"]]):
                row["refunded_units"] += r["qty"]
                row["refund_vnd"] += r["refund_vnd"]

    def compare(row, ref):
        ref["net_vnd"] = ref["sales_vnd"] - ref["refund_vnd"]
        if any(row[k] != ref[k] for k in COLUMNS) or row.get("orders") != ref.get("orders"):
            raise ValueError("SQL and Python disagree")

    weekly_rows = sku_rows = 0
    with connect() as db:
        for store in STORES:
            params = {
                name: json.dumps([r for r in rows if r["store_id"] == store], default=str)
                for name, rows in zip(
                    ("orders", "items", "refunds"), (orders, items, refunds), strict=True
                )
            }
            for offset in range(0, 14, 2):
                start = START_DAY + timedelta(weeks=offset)
                result = db.execute(
                    query("weekly"), dict(params, store=store, start=start)
                ).fetchall()
                assert [r["week_of"] for r in result] == [
                    start.date(),
                    start.date() + timedelta(weeks=1),
                ]
                for j, row in enumerate(result):
                    compare(row, weekly[store, offset + j])
                    weekly_rows += 1
            lines = db.execute(
                query("products"), dict(params, store=store, start=START_DAY, end=START)
            ).fetchall()
            assert {r["sku"] for r in lines} == products and len(lines) == 100
            for line in lines:
                compare(line, by_sku[store, line["sku"]])
                sku_rows += 1
    result = dict(
        source="Synthetic in-memory inputs, PostgreSQL CTEs and independent Python event totals",
        start=START_DAY.date().isoformat(),
        end_exclusive=START.date().isoformat(),
        stores=len(STORES),
        customers=len(customers),
        skus=len(products),
        orders=len(orders),
        lines=len(items),
        cancelled=sum(o["status"] == "cancelled" for o in orders),
        refunds=len(refunds),
        refunds_after_window=sum(r["returned_at"] >= START for r in refunds),
        matched_store_weeks=weekly_rows,
        matched_store_skus=sku_rows,
        net_vnd=sum(r["net_vnd"] for r in weekly.values()),
    )
    print(result)
    Path("evaluations/finance-scale.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    run()
