from datetime import datetime

from src.services.search_news_service import search_news as fetch_search_news
from src.schemas.source import SourceId


def search_news(
    query: str, source_ids: list[SourceId] | None = None
) -> list[dict[str, str]]:
    """Search news across selected sources in parallel.

    Returns matching items with title, URL, publication date (ISO 8601 or
    relative text when available), and summary when available.

    Fails if the query is empty, no source IDs are provided, a source is
    unsupported, or a search page cannot be fetched or parsed.

    Args:
        query: Terms to search for.
        source_ids: Source IDs to search. If omitted, searches all supported sources.
    """
    results = []
    for article in fetch_search_news(query, source_ids):
        item = {
            "title": article.title,
            "url": str(article.url),
        }
        if article.published_at is not None:
            item["published_at"] = (
                article.published_at.isoformat()
                if isinstance(article.published_at, datetime)
                else article.published_at
            )
        if article.summary is not None:
            item["summary"] = article.summary
        results.append(item)
    return results
