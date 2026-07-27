"""Core orchestration: check each ticker, and alert when it moves enough."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Optional

from .config import Settings, Ticker
from .news_client import Article, NewsClient
from .notifier import Notifier
from .stock_client import DailyMove, StockClient

logger = logging.getLogger(__name__)


@dataclass
class AlertResult:
    """Outcome of checking a single ticker."""

    ticker: Ticker
    move: Optional[DailyMove] = None
    alerted: bool = False
    error: Optional[str] = None


def format_alert(ticker: Ticker, move: DailyMove, articles: List[Article]) -> str:
    """Build the human-readable alert body."""
    lines = [
        f"{ticker.company} ({ticker.symbol}): "
        f"{move.arrow} {move.percent_change:+.2f}% "
        f"({move.previous_close:.2f} -> {move.latest_close:.2f})",
    ]
    if articles:
        lines.append("")
        for article in articles:
            lines.append(f"* {article.title}")
            lines.append(f"  {article.description}")
    else:
        lines.append("")
        lines.append("(No recent news found.)")
    return "\n".join(lines)


class Monitor:
    """Checks a watchlist and dispatches alerts for significant moves."""

    def __init__(
        self,
        settings: Settings,
        stock_client: StockClient,
        news_client: NewsClient,
        notifier: Notifier,
    ):
        self._settings = settings
        self._stock = stock_client
        self._news = news_client
        self._notifier = notifier

    def check(self, ticker: Ticker) -> AlertResult:
        """Check a single ticker and send an alert if it crossed the threshold."""
        try:
            move = self._stock.get_daily_move(ticker.symbol)
        except Exception as exc:  # noqa: BLE001 - surface per-ticker failures, keep going
            logger.warning("Could not fetch %s: %s", ticker.symbol, exc)
            return AlertResult(ticker=ticker, error=str(exc))

        change = move.percent_change
        if abs(change) < self._settings.threshold_percent:
            logger.info(
                "%s moved %+.2f%% (below %.2f%% threshold) - no alert.",
                ticker.symbol,
                change,
                self._settings.threshold_percent,
            )
            return AlertResult(ticker=ticker, move=move, alerted=False)

        logger.info("%s moved %+.2f%% - fetching news and alerting.", ticker.symbol, change)
        try:
            articles = self._news.top_articles(ticker.company, self._settings.article_count)
        except Exception as exc:  # noqa: BLE001 - still alert on the move without news
            logger.warning("Could not fetch news for %s: %s", ticker.company, exc)
            articles = []

        self._notifier.send(format_alert(ticker, move, articles))
        return AlertResult(ticker=ticker, move=move, alerted=True)

    def run(self, watchlist: List[Ticker]) -> List[AlertResult]:
        """Check every ticker in the watchlist and return the results."""
        return [self.check(ticker) for ticker in watchlist]
