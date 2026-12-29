import json
from math import ceil
from pathlib import Path


def test_hand_calculation():
    cases = json.loads(Path("data/benchmark/demo.json").read_text())
    assert [c["id"] for c in cases] == ["policy", "stock", "risk"]
    row = cases[-1]["expected"]
    available = row["on_hand"] - row["reserved"]
    assert available == row["available"] == 11
    assert available / (row["sold_units"] / 14) == row["days_cover"] == 5.5
    assert ceil((22 - available) / 4) * 4 == row["suggested_qty"] == 12
    assert cases[0]["expected"]["source"] == row["source"]
