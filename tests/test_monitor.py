from typing import List

from stock_alerts.config import Settings, Ticker
from stock_alerts.news_client import Article
from stock_alerts.monitor import Monitor, format_alert
from stock_alerts.stock_client import DailyMove


class FakeStock:
    def __init__(self, move):
        self._move = move

    def get_daily_move(self, symbol):
        return self._move


class FakeNews:
    def __init__(self, articles):
        self._articles = articles

    def top_articles(self, query, limit=3):
        return self._articles[:limit]


class RecordingNotifier:
    def __init__(self):
        self.messages: List[str] = []

    def send(self, message):
        self.messages.append(message)


def make_settings(threshold=5.0, article_count=3):
    return Settings(
        stock_api_key="s",
        news_api_key="n",
        threshold_percent=threshold,
        article_count=article_count,
    )


TICKER = Ticker(symbol="GHL", company="Greenhill Inc")


def test_alerts_when_move_exceeds_threshold():
    move = DailyMove(symbol="GHL", latest_close=110, previous_close=100)  # +10%
    notifier = RecordingNotifier()
    monitor = Monitor(
        make_settings(threshold=5.0),
        FakeStock(move),
        FakeNews([Article("Big news", "It moved a lot.")]),
        notifier,
    )

    result = monitor.check(TICKER)

    assert result.alerted is True
    assert len(notifier.messages) == 1
    assert "GHL" in notifier.messages[0]


def test_no_alert_when_move_below_threshold():
    move = DailyMove(symbol="GHL", latest_close=101, previous_close=100)  # +1%
    notifier = RecordingNotifier()
    monitor = Monitor(make_settings(threshold=5.0), FakeStock(move), FakeNews([]), notifier)

    result = monitor.check(TICKER)

    assert result.alerted is False
    assert notifier.messages == []


def test_negative_move_triggers_alert():
    move = DailyMove(symbol="GHL", latest_close=90, previous_close=100)  # -10%
    notifier = RecordingNotifier()
    monitor = Monitor(make_settings(threshold=5.0), FakeStock(move), FakeNews([]), notifier)

    result = monitor.check(TICKER)

    assert result.alerted is True
    assert result.move.direction == "down"


def test_fewer_than_three_articles_does_not_crash():
    move = DailyMove(symbol="GHL", latest_close=110, previous_close=100)
    notifier = RecordingNotifier()
    # Only one article available even though article_count is 3.
    monitor = Monitor(
        make_settings(threshold=5.0, article_count=3),
        FakeStock(move),
        FakeNews([Article("Only one", "Just a single story.")]),
        notifier,
    )

    result = monitor.check(TICKER)

    assert result.alerted is True
    assert "Only one" in notifier.messages[0]


def test_stock_fetch_error_is_captured_not_raised():
    class BrokenStock:
        def get_daily_move(self, symbol):
            raise RuntimeError("network down")

    notifier = RecordingNotifier()
    monitor = Monitor(make_settings(), BrokenStock(), FakeNews([]), notifier)

    result = monitor.check(TICKER)

    assert result.error is not None
    assert result.alerted is False
    assert notifier.messages == []


def test_format_alert_contains_percentage_and_prices():
    move = DailyMove(symbol="GHL", latest_close=110, previous_close=100)
    text = format_alert(TICKER, move, [Article("Headline", "Description")])
    assert "+10.00%" in text
    assert "100.00 -> 110.00" in text
    assert "Headline" in text


def test_format_alert_handles_no_news():
    move = DailyMove(symbol="GHL", latest_close=90, previous_close=100)
    text = format_alert(TICKER, move, [])
    assert "No recent news" in text
