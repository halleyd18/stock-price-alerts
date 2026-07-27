import json

import pytest

from stock_alerts.config import ConfigError, Settings, Ticker, load_watchlist


def test_ticker_requires_symbol_and_company():
    with pytest.raises(ConfigError):
        Ticker(symbol="", company="Nope")


def test_from_env_requires_core_keys(monkeypatch):
    monkeypatch.delenv("STOCK_API_KEY", raising=False)
    monkeypatch.delenv("NEWS_API_KEY", raising=False)
    # Avoid picking up a real .env during tests.
    monkeypatch.setattr("stock_alerts.config.load_dotenv", lambda *a, **k: None)
    with pytest.raises(ConfigError):
        Settings.from_env(require_sms=False)


def test_from_env_dry_run_skips_sms(monkeypatch):
    monkeypatch.setattr("stock_alerts.config.load_dotenv", lambda *a, **k: None)
    monkeypatch.setenv("STOCK_API_KEY", "s")
    monkeypatch.setenv("NEWS_API_KEY", "n")
    for var in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM_NUMBER", "TWILIO_TO_NUMBER"):
        monkeypatch.delenv(var, raising=False)

    settings = Settings.from_env(require_sms=False)
    assert settings.stock_api_key == "s"
    assert settings.threshold_percent == 5.0


def test_load_watchlist(tmp_path):
    path = tmp_path / "watchlist.json"
    path.write_text(json.dumps([{"symbol": "ghl", "company": "Greenhill Inc"}]))
    tickers = load_watchlist(path)
    assert tickers == [Ticker(symbol="GHL", company="Greenhill Inc")]


def test_load_watchlist_missing_file(tmp_path):
    with pytest.raises(ConfigError):
        load_watchlist(tmp_path / "nope.json")


def test_load_watchlist_bad_json(tmp_path):
    path = tmp_path / "watchlist.json"
    path.write_text("{ not json")
    with pytest.raises(ConfigError):
        load_watchlist(path)
