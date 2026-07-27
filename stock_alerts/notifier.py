"""Delivery backends for alerts: SMS via Twilio, or plain console output."""

from __future__ import annotations

from typing import Protocol


class Notifier(Protocol):
    """Anything that can deliver an alert message."""

    def send(self, message: str) -> None:  # pragma: no cover - interface only
        ...


class ConsoleNotifier:
    """Prints alerts to stdout. Used for dry runs and local testing."""

    def send(self, message: str) -> None:
        print("\n" + "=" * 48)
        print(message)
        print("=" * 48 + "\n")


class TwilioNotifier:
    """Sends alerts as SMS through Twilio.

    The Twilio client is imported lazily so the package is usable (and testable,
    and installable) without the twilio dependency when only console output is needed.
    """

    def __init__(self, account_sid: str, auth_token: str, from_number: str, to_number: str):
        self._account_sid = account_sid
        self._auth_token = auth_token
        self._from_number = from_number
        self._to_number = to_number
        self._client = None

    def _get_client(self):
        if self._client is None:
            from twilio.rest import Client

            self._client = Client(self._account_sid, self._auth_token)
        return self._client

    def send(self, message: str) -> None:
        sms = self._get_client().messages.create(
            body=message,
            from_=self._from_number,
            to=self._to_number,
        )
        print(f"Sent SMS (sid={sms.sid})")
