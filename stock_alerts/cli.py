"""Command-line entry point for the stock alerter."""

from __future__ import annotations

import argparse
import logging
import sys
from typing import List, Optional

from .config import ConfigError, Settings, Ticker, load_watchlist
from .news_client import NewsClient
from .notifier import ConsoleNotifier, Notifier, TwilioNotifier
from .stock_client import StockClient
from .monitor import Monitor


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stock-alerts",
        description="Alert when a watched stock makes a big daily move, with the news behind it.",
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--watchlist",
        metavar="PATH",
        help="Path to a JSON watchlist file of {symbol, company} objects.",
    )
    source.add_argument(
        "--symbol",
        help="A single ticker symbol to check (use with --company).",
    )
    parser.add_argument(
        "--company",
        help="Company name for --symbol, used to search the news.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        help="Override the percent move that triggers an alert (default from env or 5.0).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print alerts to the console instead of sending SMS.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose (INFO-level) logging.",
    )
    return parser


def resolve_watchlist(args: argparse.Namespace) -> List[Ticker]:
    if args.watchlist:
        return load_watchlist(args.watchlist)
    if args.symbol:
        if not args.company:
            raise ConfigError("--symbol requires --company.")
        return [Ticker(symbol=args.symbol.upper(), company=args.company)]
    # Default: fall back to a watchlist.json in the working directory if present.
    return load_watchlist("watchlist.json")


def build_notifier(settings: Settings, dry_run: bool) -> Notifier:
    if dry_run:
        return ConsoleNotifier()
    return TwilioNotifier(
        account_sid=settings.twilio_sid,
        auth_token=settings.twilio_token,
        from_number=settings.twilio_from,
        to_number=settings.twilio_to,
    )


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(message)s",
    )

    try:
        settings = Settings.from_env(require_sms=not args.dry_run)
        if args.threshold is not None:
            settings.threshold_percent = args.threshold
        watchlist = resolve_watchlist(args)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    monitor = Monitor(
        settings=settings,
        stock_client=StockClient(settings.stock_api_key),
        news_client=NewsClient(settings.news_api_key),
        notifier=build_notifier(settings, args.dry_run),
    )

    results = monitor.run(watchlist)

    alerted = sum(1 for r in results if r.alerted)
    errored = sum(1 for r in results if r.error)
    print(
        f"Checked {len(results)} ticker(s): {alerted} alert(s), {errored} error(s)."
    )
    return 1 if errored and alerted == 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
