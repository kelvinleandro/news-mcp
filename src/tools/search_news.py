from datetime import datetime

from src.services.search_news_service import search_news as fetch_search_news
from src.schemas.source import SourceId


def search_news(
    query: str, source_ids: list[SourceId] | None = None
) -> list[dict[str, str]]:
    """Search news from selected sources.

    Args:
        query: Terms to search for.
        source_ids: Source IDs to search. If omitted, searches all sources that
            currently have a search adapter.

    Returns:
        Matching news with title, URL, publication date in ISO 8601 format,
        and summary when available.

    Raises:
        ValueError: If the query is empty.
            If no source IDs are provided, or a source has no search adapter.
        RuntimeError: If a search page cannot be fetched or parsed.
    """
    results = []
    for article in fetch_search_news(query, source_ids):
        item = {
            "title": article.title,
            "url": str(article.url),
            "published_at": (
                article.published_at.isoformat()
                if isinstance(article.published_at, datetime)
                else article.published_at
            ),
        }
        if article.summary is not None:
            item["summary"] = article.summary
        results.append(item)
    return results
