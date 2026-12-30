from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts import bigquery_check as b


@pytest.mark.integration
def test_local_snapshot():
    s = b.snapshot()
    assert len(s["catalog"]) == 8
    assert len(s["items"]) == 72
    assert all(r["store_id"] == "HN01" for r in s["items"])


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
