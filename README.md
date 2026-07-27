# stock-alerts

Get a text message when a stock you care about makes a big daily move — along with
the news headlines that probably explain why.

It checks the closing price of each ticker in your watchlist against the previous
trading day. If the move is larger than your threshold (default 5%), it pulls the
top news stories for that company and sends you an SMS.

## How it works

```
Alpha Vantage  ──►  daily closes  ──►  |Δ%| ≥ threshold?  ──►  NewsAPI  ──►  Twilio SMS
```

Three small clients (stock, news, SMS) are wired together by a `Monitor`. Each piece
is isolated behind an interface, so the whole thing is unit-tested without hitting a
single live API.

## Features

- **Watchlist support** — monitor many tickers from a JSON file, not just one.
- **Configurable threshold** — via env var or `--threshold`.
- **Dry-run mode** — print alerts to the console instead of sending SMS (no Twilio
  account needed to try it).
- **Resilient** — a failure fetching one ticker (or its news) doesn't stop the rest,
  and rate-limit responses from Alpha Vantage are detected and reported clearly.
- **Tested** — unit tests cover price math, thresholds, formatting, and error paths.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env   # then fill in your API keys
```

Get free API keys from:

- Alpha Vantage — https://www.alphavantage.co/support/#api-key
- NewsAPI — https://newsapi.org/account
- Twilio (only for real SMS) — https://www.twilio.com/console

## Usage

Try it without Twilio by printing alerts to the console:

```bash
python -m stock_alerts.cli --symbol TSLA --company "Tesla" --dry-run --verbose
```

Monitor a whole watchlist and send real texts:

```bash
cp watchlist.example.json watchlist.json   # edit to taste
python -m stock_alerts.cli --watchlist watchlist.json
```

Lower the trigger to a 2% move:

```bash
python -m stock_alerts.cli --watchlist watchlist.json --threshold 2
```

If you install the package (`pip install -e .`), the same thing is available as a
`stock-alerts` command.

### Watchlist format

```json
[
  { "symbol": "GHL", "company": "Greenhill Inc" },
  { "symbol": "TSLA", "company": "Tesla" }
]
```

### Running on a schedule

Alerts are meant to run once per trading day (after the close). A simple cron entry
at 5pm on weekdays:

```cron
0 17 * * 1-5  cd /path/to/stock-alerts && .venv/bin/python -m stock_alerts.cli --watchlist watchlist.json
```

## Development

```bash
pip install -r requirements-dev.txt
pytest
```

## License

MIT — see [LICENSE](LICENSE).
