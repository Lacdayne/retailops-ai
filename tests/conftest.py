"""Never point automated tests at a real Lark recipient or persistent user data."""

import pytest


@pytest.fixture(autouse=True)
def isolated_delivery(monkeypatch, tmp_path):
    monkeypatch.setenv("LARK_DELIVERY_MODE", "mock")
    for key in ("LARK_APP_ID", "LARK_CHAT_ID", "LARK_APP_SECRET"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("REPORT_DB", str(tmp_path / "ledger.sqlite"))
    monkeypatch.setenv("MEMORY_DB", str(tmp_path / "conversations.sqlite"))
