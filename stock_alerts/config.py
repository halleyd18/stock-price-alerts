"""Configuration loaded from environment variables and an optional watchlist file."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from dotenv import load_dotenv


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class Ticker:
    """A single symbol to watch, paired with the company name used for news search."""

    symbol: str
    company: str

    def __post_init__(self) -> None:
        if not self.symbol or not self.company:
            raise ConfigError("Each watchlist entry needs both a 'symbol' and a 'company'.")


@dataclass
class Settings:
    """All runtime configuration for the alerter."""

    stock_api_key: str
    news_api_key: str
    twilio_sid: str = ""
    twilio_token: str = ""
    twilio_from: str = ""
    twilio_to: str = ""
    threshold_percent: float = 5.0
    article_count: int = 3

    @classmethod
    def from_env(cls, require_sms: bool = True) -> "Settings":
        """Build settings from environment variables (loading a .env file if present).

        When ``require_sms`` is False the Twilio credentials are optional, which is
        handy for dry runs that only print to the console.
        """
        load_dotenv()

        stock_api_key = os.getenv("STOCK_API_KEY", "")
        news_api_key = os.getenv("NEWS_API_KEY", "")

        missing = [
            name
            for name, value in (
                ("STOCK_API_KEY", stock_api_key),
                ("NEWS_API_KEY", news_api_key),
            )
            if not value
        ]
        if missing:
            raise ConfigError(
                "Missing required environment variables: "
                + ", ".join(missing)
                + ". See .env.example."
            )

        twilio_sid = os.getenv("TWILIO_ACCOUNT_SID", "")
        twilio_token = os.getenv("TWILIO_AUTH_TOKEN", "")
        twilio_from = os.getenv("TWILIO_FROM_NUMBER", "")
        twilio_to = os.getenv("TWILIO_TO_NUMBER", "")

        if require_sms:
            sms_missing = [
                name
                for name, value in (
                    ("TWILIO_ACCOUNT_SID", twilio_sid),
                    ("TWILIO_AUTH_TOKEN", twilio_token),
                    ("TWILIO_FROM_NUMBER", twilio_from),
                    ("TWILIO_TO_NUMBER", twilio_to),
                )
                if not value
            ]
            if sms_missing:
                raise ConfigError(
                    "SMS is enabled but these variables are missing: "
                    + ", ".join(sms_missing)
                    + ". Set them, or run with --dry-run to skip SMS."
                )

        return cls(
            stock_api_key=stock_api_key,
            news_api_key=news_api_key,
            twilio_sid=twilio_sid,
            twilio_token=twilio_token,
            twilio_from=twilio_from,
            twilio_to=twilio_to,
            threshold_percent=float(os.getenv("THRESHOLD_PERCENT", "5.0")),
            article_count=int(os.getenv("ARTICLE_COUNT", "3")),
        )


def load_watchlist(path: str | os.PathLike[str]) -> List[Ticker]:
    """Load a watchlist from a JSON file.

    Expected format::

        [
            {"symbol": "GHL", "company": "Greenhill Inc"},
            {"symbol": "TSLA", "company": "Tesla"}
        ]
    """
    file_path = Path(path)
    if not file_path.exists():
        raise ConfigError(f"Watchlist file not found: {file_path}")

    try:
        raw = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Watchlist file is not valid JSON: {exc}") from exc

    if not isinstance(raw, list) or not raw:
        raise ConfigError("Watchlist must be a non-empty JSON array of {symbol, company}.")

    return [Ticker(symbol=str(item["symbol"]).upper(), company=str(item["company"])) for item in raw]
