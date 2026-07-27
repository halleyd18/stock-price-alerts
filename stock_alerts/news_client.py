"""Client for fetching news headlines from NewsAPI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import requests

API_URL = "https://newsapi.org/v2/everything"
DEFAULT_TIMEOUT = 15


class NewsError(RuntimeError):
    """Raised when news cannot be retrieved."""


@dataclass
class Article:
    title: str
    description: str


class NewsClient:
    """Thin wrapper around the NewsAPI 'everything' endpoint."""

    def __init__(self, api_key: str, timeout: int = DEFAULT_TIMEOUT):
        self._api_key = api_key
        self._timeout = timeout

    def top_articles(self, query: str, limit: int = 3) -> List[Article]:
        """Return up to ``limit`` of the most relevant recent articles for a query.

        Returns fewer than ``limit`` (possibly zero) when NewsAPI has less coverage,
        rather than raising — the caller decides how to present a short list.
        """
        params = {
            "q": query,
            "language": "en",
            "sortBy": "relevancy",
            "pageSize": max(limit, 1),
            "apiKey": self._api_key,
        }
        response = requests.get(API_URL, params=params, timeout=self._timeout)
        response.raise_for_status()
        payload = response.json()

        if payload.get("status") != "ok":
            raise NewsError(f"NewsAPI error for '{query}': {payload.get('message', 'unknown error')}")

        articles = payload.get("articles", [])[:limit]
        return [
            Article(
                title=(item.get("title") or "No title").strip(),
                description=(item.get("description") or "No description available.").strip(),
            )
            for item in articles
        ]
