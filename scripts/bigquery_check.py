"""Synthetic, parameter-only BigQuery comparison. No external access by default."""

import argparse
import json
from pathlib import Path

from backend.app.settings import AS_OF, START, STORE
from backend.app.store import connect, read

LIMIT = 10 * 1024 * 1024


def snapshot():
    with connect() as db:
        cat = db.execute(
            "SELECT sku, listed<=%s AS eligible FROM v_catalog WHERE store_id=%s ORDER BY sku",
            (START.date(), STORE),
        ).fetchall()
        items = db.execute(
            """SELECT o.store_id,i.sku,i.qty,o.completed_at FROM v_orders o
            JOIN v_items i ON o.id=i.order_id AND o.store_id=i.store_id
            WHERE o.store_id=%s ORDER BY o.completed_at,o.id,i.sku""",
            (STORE,),
        ).fetchall()
        complete = db.execute(
            "SELECT count(*) n FROM v_coverage WHERE store_id=%s AND day>=%s AND day<%s AND complete",
            (STORE, START.date(), AS_OF.date()),
        ).fetchone()["n"]
    if complete != 14 or len(cat) != 8 or len(items) != 72:
        raise ValueError("Expected the intact synthetic demo")
    for i in items:
        i["completed_at"] = i["completed_at"].isoformat()
    return {"catalog": cat, "items": items}


def query_bigquery_summary(client, bq, data):
    params = [
        bq.ScalarQueryParameter("store", "STRING", STORE),
        bq.ScalarQueryParameter("start_time", "TIMESTAMP", START),
        bq.ScalarQueryParameter("end_time", "TIMESTAMP", AS_OF),
        bq.ScalarQueryParameter("snapshot", "STRING", json.dumps(data)),
    ]
    sql = Path("db/bigquery.sql").read_text()

    def config(dry):
        return bq.QueryJobConfig(
            dry_run=dry, maximum_bytes_billed=LIMIT, use_query_cache=False, query_parameters=params
        )

    dry = client.query(sql, job_config=config(True))
    if dry.total_bytes_processed != 0:
        raise RuntimeError("Only a zero-byte estimate is allowed")
    job = client.query(sql, job_config=config(False))
    rows = [dict(r) for r in job.result(timeout=60)]
    expected = [{"sku": r["sku"], "sold_units": r["sold_units"]} for r in read("sales", STORE)]
    return dict(
        job_id=job.job_id,
        scanned=job.total_bytes_processed,
        billed=job.total_bytes_billed,
        estimate="N/A",
        matched=rows == expected,
        rows=rows,
        postgres=expected,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--project")
    p.add_argument("--execute", action="store_true")
    args = p.parse_args()
    data = snapshot()
    dest = Path("runtime/snapshot.json")
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print("Saved synthetic rows locally:", len(data["items"]))
    if args.execute:
        if not args.project:
            p.error("Provide an approved sandbox project")
        from google.cloud import bigquery

        report = query_bigquery_summary(bigquery.Client(project=args.project), bigquery, data)
        Path("runtime/reconciliation.json").write_text(json.dumps(report, indent=2) + "\n")
        if not report["matched"]:
            raise SystemExit("Mismatch")
