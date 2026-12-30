"""Fixed-window read tools for the reporting screen. No model-selected queries."""

from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from .settings import AS_OF, START, STORE
from .store import connect

PARAMS = dict(store=STORE, start=START, end=AS_OF)
COLUMNS = ("units", "sales_vnd", "refunded_units", "refund_vnd", "net_vnd")


def get_sales_summary(db):
    return db.execute(Path("db/weekly.sql").read_text(), PARAMS).fetchall()


def get_top_products(db):
    return db.execute(Path("db/products.sql").read_text(), PARAMS).fetchall()


def get_return_statistics(totals):
    units = totals["units"]
    return dict(
        numerator=totals["refunded_units"],
        denominator=units,
        percent=str(
            (Decimal(totals["refunded_units"]) * 100 / units).quantize(
                Decimal("0.001"), rounding=ROUND_HALF_UP
            )
        )
        if units
        else None,
    )


def get_order_details(order_id, role):
    if role != "manager":
        raise PermissionError("restricted_order")
    with connect() as db:
        return db.execute(
            """SELECT i.sku,i.qty,i.unit_vnd,i.discount_vnd,
          i.qty::bigint*i.unit_vnd-i.discount_vnd AS sales_vnd,
          COALESCE((SELECT SUM(r.refund_vnd) FROM v_returns r
            WHERE (r.store_id,r.order_id,r.sku)=(i.store_id,i.order_id,i.sku)
            AND r.returned_at<%(end)s),0) AS refunded_to_date_vnd
          FROM v_orders o JOIN v_items i ON (o.id,o.store_id)=(i.order_id,i.store_id)
          WHERE o.store_id=%(store)s AND o.id=%(id)s
            AND o.completed_at>=%(start)s AND o.completed_at<%(end)s ORDER BY i.sku""",
            dict(PARAMS, id=order_id),
        ).fetchall()


def overview(role):
    if role not in ("manager", "analyst"):
        raise PermissionError("restricted_finance")
    with connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        weeks = get_sales_summary(db)
        products = get_top_products(db)
    totals = {key: sum(r[key] for r in weeks) for key in (*COLUMNS, "orders")}
    if len(weeks) != 2 or any(totals[k] != sum(p[k] for p in products) for k in COLUMNS):
        raise ValueError("weekly_reconciliation_failed")
    return dict(
        store=STORE,
        start=START.date().isoformat(),
        end_exclusive=AS_OF.date().isoformat(),
        weeks=weeks,
        products=products,
        totals=totals,
        returns=get_return_statistics(totals),
        change_vnd=weeks[1]["net_vnd"] - weeks[0]["net_vnd"],
    )
