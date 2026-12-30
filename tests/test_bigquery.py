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
