"""Multi-source topic research module."""

from __future__ import annotations

import asyncio
from typing import Any

import feedparser
import httpx
from rich.console import Console

from vidigest.models import ResearchResult

console = Console()

RSS_FEEDS = [
    "https://hnrss.org/newest",
    "https://feeds.arstechnica.com/arstechnica/index",
    "https://www.theverge.com/rss/index.xml",
]

GITHUB_API = "https://api.github.com/search/repositories"


async def research_topic(topic: str, config: dict[str, Any] | None = None) -> list[ResearchResult]:
    """Gather research from multiple sources on a given topic."""
    config = config or {}
    results: list[ResearchResult] = []

    console.print(f"[bold cyan]Researching topic:[/] {topic}")

    # Run all research tasks concurrently
    tasks = [
        _search_web(topic, config),
        _search_rss(topic),
        _search_github(topic),
    ]

    gathered = await asyncio.gather(*tasks, return_exceptions=True)

    for source_results in gathered:
        if isinstance(source_results, Exception):
            console.print(f"[yellow]Warning:[/] research source failed: {source_results}")
            continue
        results.extend(source_results)

    # Sort by relevance and take top results
    results.sort(key=lambda r: r.relevance, reverse=True)
    top_results = results[:10]

    console.print(f"[green]Found {len(top_results)} relevant results[/]")
    return top_results


async def _search_web(topic: str, config: dict[str, Any]) -> list[ResearchResult]:
    """Search the web for topic-related information."""
    results = []
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            # Use DuckDuckGo instant answer API as a free search alternative
            resp = await client.get(
                "https://api.duckduckgo.com/",
                params={"q": topic, "format": "json", "no_html": 1},
            )
            if resp.status_code == 200:
                data = resp.json()
                # Abstract (main result)
                if data.get("Abstract"):
                    results.append(
                        ResearchResult(
                            source="web",
                            title=data.get("Heading", topic),
                            summary=data["Abstract"],
                            url=data.get("AbstractURL", ""),
                            relevance=1.0,
                        )
                    )
                # Related topics
                for item in data.get("RelatedTopics", [])[:5]:
                    if isinstance(item, dict) and item.get("Text"):
                        results.append(
                            ResearchResult(
                                source="web",
                                title=item.get("Text", "")[:80],
                                summary=item.get("Text", ""),
                                url=item.get("FirstURL", ""),
                                relevance=0.7,
                            )
                        )
    except Exception as exc:
        console.print(f"[dim]Web search note: {exc}[/]")
    return results


async def _search_rss(topic: str) -> list[ResearchResult]:
    """Search RSS feeds for topic-related articles."""
    results = []
    topic_lower = topic.lower()
    keywords = topic_lower.split()

    for feed_url in RSS_FEEDS:
        try:
            feed = await asyncio.to_thread(feedparser.parse, feed_url)
            for entry in feed.entries[:20]:
                title = entry.get("title", "")
                summary = entry.get("summary", entry.get("description", ""))
                combined = f"{title} {summary}".lower()

                # Simple keyword matching
                matches = sum(1 for kw in keywords if kw in combined)
                if matches > 0:
                    relevance = min(matches / len(keywords), 1.0) * 0.8
                    results.append(
                        ResearchResult(
                            source="rss",
                            title=title,
                            summary=_strip_html(summary)[:300],
                            url=entry.get("link", ""),
                            relevance=relevance,
                        )
                    )
        except Exception:
            continue
    return results


async def _search_github(topic: str) -> list[ResearchResult]:
    """Search GitHub for trending repositories related to topic."""
    results = []
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                GITHUB_API,
                params={
                    "q": topic,
                    "sort": "stars",
                    "order": "desc",
                    "per_page": 5,
                },
                headers={"Accept": "application/vnd.github.v3+json"},
            )
            if resp.status_code == 200:
                data = resp.json()
                for repo in data.get("items", []):
                    desc = repo.get("description") or ""
                    results.append(
                        ResearchResult(
                            source="github",
                            title=repo["full_name"],
                            summary=desc[:300],
                            url=repo["html_url"],
                            relevance=0.6,
                        )
                    )
    except Exception as exc:
        console.print(f"[dim]GitHub search note: {exc}[/]")
    return results


def _strip_html(text: str) -> str:
    """Simple HTML tag stripper."""
    import re
    return re.sub(r"<[^>]+>", "", text).strip()
