"""Reset the isolated synthetic database only. Requires --reset-demo."""

import argparse
import os
from datetime import timedelta
from pathlib import Path

import psycopg
from psycopg import sql

from backend.app.settings import AS_OF, SKUS, START

# SKU order is locked in settings. Last variant is intentionally too new.
UNITS = [28, 14, 28, 0, 0, 15, 21, 0]
STOCK = [(14, 3), (4, 1), (16, 0), (5, 0), (0, 0), (6, 1), (0, 0), (10, 0)]


def seed():
    with psycopg.connect(
        host=os.getenv("PGHOST", "127.0.0.1"),
        port=os.getenv("PGPORT", "55432"),
        dbname="retail",
        user="postgres",
        password=os.environ["DB_ADMIN_PASSWORD"],
    ) as db:
        if not db.execute("SELECT 1 FROM pg_roles WHERE rolname='retail_reader'").fetchone():
            db.execute("CREATE ROLE retail_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE")
        db.execute(
            sql.SQL("ALTER ROLE retail_reader PASSWORD {}").format(
                sql.Literal(os.environ["DB_READER_PASSWORD"])
            )
        )
        db.execute(Path("db/001_schema.sql").read_text())
        db.execute(
            "TRUNCATE returns, order_items, orders, sales_coverage, inventory_snapshots, store_skus, product_variants, stores"
        )
        for i, sku in enumerate(SKUS):
            db.execute(
                "INSERT INTO product_variants VALUES (%s,%s,%s,%s)",
                (sku, *sku.split("-"), (i + 1) * 100000),
            )
        order_id = 0

        def order(store, i, n, ts, status="completed", discount=0):
            nonlocal order_id
            order_id += 1
            db.execute("INSERT INTO orders VALUES (%s,%s,%s,%s)", (order_id, store, status, ts))
            db.execute(
                "INSERT INTO order_items VALUES (%s,%s,%s,%s,%s,%s)",
                (order_id, store, SKUS[i], n, (i + 1) * 100000, discount),
            )
            return order_id

        for store in ["HN01", "HCM01"]:
            db.execute("INSERT INTO stores VALUES (%s)", (store,))
            for day in range(14):
                db.execute(
                    "INSERT INTO sales_coverage VALUES (%s,%s,true)",
                    (store, START.date() + timedelta(days=day)),
                )
            for i, sku in enumerate(SKUS):
                listed = START.date() + timedelta(days=10 if i == 7 else -100)
                db.execute("INSERT INTO store_skus VALUES (%s,%s,%s)", (store, sku, listed))
                db.execute(
                    "INSERT INTO inventory_snapshots VALUES (%s,%s,%s,%s,%s)",
                    (store, sku, AS_OF, *STOCK[i]),
                )
                for d in range(14):
                    total = UNITS[i] + (140 if i == 0 and store == "HCM01" else 0)
                    qty = total // 14 + int(d < total % 14)
                    if qty:
                        order(
                            store,
                            i,
                            qty,
                            START + timedelta(days=d, hours=0 if d == 0 else 12),
                            discount=10000 if i == 0 and d == 0 else 0,
                        )
            order(store, 0, 99, AS_OF - timedelta(seconds=1), "cancelled")
            order(store, 0, 99, AS_OF)
            order(store, 0, 2, START - timedelta(days=2))
        db.execute(
            "INSERT INTO returns VALUES (1,1,'BAG-BLK',%s,95000,1),(2,2,'BAG-BLK',%s,100000,1)",
            (START + timedelta(days=5), AS_OF + timedelta(days=1)),
        )
    print("Loaded synthetic snapshot. Two stores, eight variants each.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset-demo", action="store_true", required=True)
    parser.parse_args()
    seed()
