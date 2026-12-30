import hashlib
import json
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts import bigquery_check as b


@pytest.mark.integration
def test_local_snapshot_matches_recorded_bigquery_job():
    """Replay the recorded result against local SQL. CI never submits a cloud job."""
    s = b.snapshot()
    receipt = json.loads(Path("evaluations/bigquery.json").read_text())
    assert len(s["catalog"]) == receipt["catalog_size"] == 8
    assert len(s["items"]) == receipt["input_lines"] == 72
    assert all(r["store_id"] == "HN01" for r in s["items"])
    assert receipt["sql_sha256"] == hashlib.sha256(Path("db/bigquery.sql").read_bytes()).hexdigest()
    assert receipt["snapshot_sha256"] == hashlib.sha256(json.dumps(s).encode()).hexdigest()
    assert receipt["start_inclusive"] == b.START.isoformat()
    assert receipt["end_exclusive"] == b.AS_OF.isoformat()
    assert receipt["store"] == b.STORE == "HN01"
    assert receipt["statement"] == "SELECT" and receipt["referenced_tables"] == 0
    assert receipt["state"] == "DONE" and receipt["cache_hit"] is False
    assert receipt["dry_run_bytes"] == receipt["processed_bytes"] == receipt["billed_bytes"] == 0
    assert receipt["maximum_bytes_billed"] == b.LIMIT
    in_window = [
        r for r in s["items"] if b.START <= datetime.fromisoformat(r["completed_at"]) < b.AS_OF
    ]
    assert len(in_window) == receipt["in_window_lines"] == 70
    local = [{"sku": r["sku"], "sold_units": r["sold_units"]} for r in b.read("sales", b.STORE)]
    assert receipt["rows"] == local and len(local) == receipt["matched_skus"] == 8
    assert sum(r["qty"] for r in in_window) == receipt["total_units"] == 106
    sold = {r["sku"]: r["sold_units"] for r in local}
    assert sold["HAT-GRY"] is None and sold["CAP-BLU"] == sold["SCARF-PNK"] == 0


@pytest.mark.parametrize("estimate", [1, None, b.LIMIT + 1])
def test_stop_before_query(estimate):
    client = Mock()
    client.query.return_value.total_bytes_processed = estimate
    sdk = SimpleNamespace(ScalarQueryParameter=lambda *args: args, QueryJobConfig=lambda **kw: kw)
    with pytest.raises(RuntimeError):
        b.query_bigquery_summary(client, sdk, {})
    assert client.query.call_count == 1
    cfg = client.query.call_args.kwargs["job_config"]
    assert cfg["dry_run"] and cfg["maximum_bytes_billed"] == b.LIMIT
    assert len(cfg["query_parameters"]) == 4


@pytest.mark.parametrize("changed", [True, False])
def test_compare_parameter_only_query(changed, monkeypatch):
    expected = [
        {"sku": "BAG-WHT", "sold_units": 21},
        {"sku": "CAP-BLU", "sold_units": 0},
        {"sku": "HAT-GRY", "sold_units": None},
    ]
    monkeypatch.setattr(b, "read", lambda kind, store: expected)
    job = Mock(job_id="synthetic-job", total_bytes_processed=0, total_bytes_billed=0)
    job.result.return_value = [dict(expected[0], sold_units=22 if changed else 21), *expected[1:]]
    client = Mock()
    client.query.side_effect = [SimpleNamespace(total_bytes_processed=0), job]
    sdk = SimpleNamespace(ScalarQueryParameter=lambda *args: args, QueryJobConfig=lambda **kw: kw)
    answer = b.query_bigquery_summary(client, sdk, {"catalog": [], "items": []})
    assert answer["matched"] is (not changed)
    dry, real = client.query.call_args_list
    assert dry.args == real.args
    a, config = (call.kwargs["job_config"] for call in [dry, real])
    assert a["dry_run"] and not config["dry_run"]
    assert config["maximum_bytes_billed"] == b.LIMIT and not config["use_query_cache"]
    assert a["query_parameters"] == config["query_parameters"]
    assert [p[0] for p in config["query_parameters"]] == [
        "store",
        "start_time",
        "end_time",
        "snapshot",
    ]
