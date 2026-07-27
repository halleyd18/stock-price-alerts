"""Client for fetching daily stock data from Alpha Vantage."""

from __future__ import annotations

from dataclasses import dataclass

import requests

API_URL = "https://www.alphavantage.co/query"
DEFAULT_TIMEOUT = 15


class StockDataError(RuntimeError):
    """Raised when stock data cannot be retrieved or parsed."""


@dataclass
class DailyMove:
    """The move between the two most recent trading days."""

    symbol: str
    latest_close: float
    previous_close: float

    @property
    def percent_change(self) -> float:
        """Signed percentage change from the previous close to the latest close."""
        if self.previous_close == 0:
            raise StockDataError(f"{self.symbol}: previous close is zero, cannot compute change.")
        return (self.latest_close - self.previous_close) / self.previous_close * 100

    @property
    def direction(self) -> str:
        return "up" if self.percent_change >= 0 else "down"

    @property
    def arrow(self) -> str:
        return "\N{UPWARDS BLACK ARROW}" if self.percent_change >= 0 else "\N{DOWNWARDS BLACK ARROW}"


class StockClient:
    """Thin wrapper around the Alpha Vantage TIME_SERIES_DAILY endpoint."""

    def __init__(self, api_key: str, timeout: int = DEFAULT_TIMEOUT):
        self._api_key = api_key
        self._timeout = timeout

    def get_daily_move(self, symbol: str) -> DailyMove:
        """Return the price move between the two most recent trading days."""
        params = {
            "function": "TIME_SERIES_DAILY",
            "symbol": symbol,
            "apikey": self._api_key,
        }
        response = requests.get(API_URL, params=params, timeout=self._timeout)
        response.raise_for_status()
        payload = response.json()

        # Alpha Vantage reports rate limits and bad symbols as 200-OK JSON, not HTTP errors.
        if "Note" in payload or "Information" in payload:
            raise StockDataError(
                f"{symbol}: Alpha Vantage throttled the request "
                f"({payload.get('Note') or payload.get('Information')})."
            )
        if "Error Message" in payload:
            raise StockDataError(f"{symbol}: {payload['Error Message']}")

        series = payload.get("Time Series (Daily)")
        if not series:
            raise StockDataError(f"{symbol}: no daily time series in response.")

        # Keys are ISO dates; sorting descending puts the most recent day first.
        dates = sorted(series.keys(), reverse=True)
        if len(dates) < 2:
            raise StockDataError(f"{symbol}: need at least two trading days, got {len(dates)}.")

        latest_close = float(series[dates[0]]["4. close"])
        previous_close = float(series[dates[1]]["4. close"])
        return DailyMove(symbol=symbol, latest_close=latest_close, previous_close=previous_close)
