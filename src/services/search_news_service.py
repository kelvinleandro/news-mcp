from collections.abc import Callable
from functools import partial

from src.adapters.scraper_news_adapter import ScraperNewsAdapter
from src.adapters.diario_do_nordeste_adapter import DiarioDoNordesteAdapter
from src.adapters.cnn_brasil_adapter import CnnBrasilAdapter
from src.adapters.g1_adapter import G1Adapter
from src.schemas.news import NewsArticle
from src.schemas.source import SourceId

_SEARCH_ADAPTERS: dict[SourceId, Callable[[], ScraperNewsAdapter]] = {
    "diario_do_nordeste": DiarioDoNordesteAdapter,
    "cnn_brasil": CnnBrasilAdapter,
    "g1": partial(G1Adapter, "g1"),
    "g1_ce": partial(G1Adapter, "g1_ce"),
}


def search_news(
    query: str, source_ids: list[SourceId] | None = None
) -> list[NewsArticle]:
    if not query.strip():
        raise ValueError("Search query cannot be empty")

    selected_sources = (
        list(_SEARCH_ADAPTERS)
        if source_ids is None
        else list(dict.fromkeys(source_ids))
    )
    if not selected_sources:
        raise ValueError("At least one source ID must be provided")

    unsupported_sources = [
        source_id for source_id in selected_sources if source_id not in _SEARCH_ADAPTERS
    ]
    if unsupported_sources:
        unsupported = ", ".join(unsupported_sources)
        raise ValueError(f"Search is not implemented for source ID(s): {unsupported}")

    articles = []
    for source_id in selected_sources:
        adapter = _SEARCH_ADAPTERS[source_id]()
        articles.extend(adapter.search(query.strip()))
    return articles
