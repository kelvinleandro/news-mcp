from src.adapters.rss_news_adapter import RssNewsAdapter
from src.schemas.news import NewsArticle
from src.schemas.source import SourceId
from src.services.source_service import list_sources


def get_latest_news(source_id: SourceId) -> list[NewsArticle]:
    sources = list_sources()
    source = next((item for item in sources if item.id == source_id), None)
    if source is None:
        available_source_ids = ", ".join(item.id for item in sources)
        raise ValueError(
            f"Unknown source ID '{source_id}'. Available source IDs: {available_source_ids}"
        )
    return RssNewsAdapter(source).get_latest_news()
