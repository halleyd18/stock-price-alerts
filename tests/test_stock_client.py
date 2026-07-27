import pytest

from stock_alerts.stock_client import DailyMove, StockClient, StockDataError


def make_series(day1_close, day2_close):
    """Build a fake Alpha Vantage payload with two trading days (newest first)."""
    return {
        "Time Series (Daily)": {
            "2022-02-08": {"4. close": str(day1_close)},
            "2022-02-07": {"4. close": str(day2_close)},
        }
    }


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


def test_percent_change_up():
    move = DailyMove(symbol="X", latest_close=105.0, previous_close=100.0)
    assert move.percent_change == pytest.approx(5.0)
    assert move.direction == "up"


def test_percent_change_down():
    move = DailyMove(symbol="X", latest_close=90.0, previous_close=100.0)
    assert move.percent_change == pytest.approx(-10.0)
    assert move.direction == "down"


def test_zero_previous_close_raises():
    move = DailyMove(symbol="X", latest_close=10.0, previous_close=0.0)
    with pytest.raises(StockDataError):
        _ = move.percent_change


def test_get_daily_move_parses_latest_two_days(monkeypatch):
    def fake_get(url, params, timeout):
        return FakeResponse(make_series(day1_close=110, day2_close=100))

    monkeypatch.setattr("stock_alerts.stock_client.requests.get", fake_get)
    client = StockClient(api_key="key")
    move = client.get_daily_move("X")
    assert move.latest_close == 110.0
    assert move.previous_close == 100.0
    assert move.percent_change == pytest.approx(10.0)


def test_rate_limit_note_raises(monkeypatch):
    def fake_get(url, params, timeout):
        return FakeResponse({"Note": "call frequency exceeded"})

    monkeypatch.setattr("stock_alerts.stock_client.requests.get", fake_get)
    with pytest.raises(StockDataError):
        StockClient(api_key="key").get_daily_move("X")


def test_missing_series_raises(monkeypatch):
    def fake_get(url, params, timeout):
        return FakeResponse({})

    monkeypatch.setattr("stock_alerts.stock_client.requests.get", fake_get)
    with pytest.raises(StockDataError):
        StockClient(api_key="key").get_daily_move("X")
