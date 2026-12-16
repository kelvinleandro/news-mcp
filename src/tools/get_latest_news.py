from datetime import datetime

from src.services.news_service import get_latest_news as fetch_latest_news
from src.schemas.source import SourceId


def get_latest_news(source_id: SourceId) -> list[dict[str, str]]:
    """Fetch the latest news from one supported source.

    Returns up to 20 items, newest first. Each item includes its title, URL,
    publication date in ISO 8601 format, and summary when available.

    Fails if `source_id` is unsupported or if the source feed cannot be fetched
    or parsed.

    Args:
        source_id: Source identifier. Supported values are `diario_do_nordeste`,
            `g1_ce`, `g1`, `folha_spaulo`, `metropoles`, `cnn_brasil`,
            `valor_economico`, and `infomoney`.
    """
    articles = fetch_latest_news(source_id)
    results = []
    for article in articles:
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
