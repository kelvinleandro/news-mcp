from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import partial

from src.adapters import (
    CnnBrasilAdapter,
    DiarioDoNordesteAdapter,
    FolhaSPauloAdapter,
    G1Adapter,
    InfoMoneyAdapter,
    MetropolesAdapter,
    ScraperNewsAdapter,
    ValorEconomicoAdapter,
)
from src.schemas.news import NewsArticle
from src.schemas.source import SourceId

_SEARCH_ADAPTERS: dict[SourceId, Callable[[], ScraperNewsAdapter]] = {
    "diario_do_nordeste": DiarioDoNordesteAdapter,
    "cnn_brasil": CnnBrasilAdapter,
    "folha_spaulo": FolhaSPauloAdapter,
    "infomoney": InfoMoneyAdapter,
    "metropoles": MetropolesAdapter,
    "valor_economico": ValorEconomicoAdapter,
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

    cleaned_query = query.strip()
    if len(selected_sources) == 1:
        return _SEARCH_ADAPTERS[selected_sources[0]]().search(cleaned_query)

    def _search_source(source_id: SourceId) -> list[NewsArticle]:
        return _SEARCH_ADAPTERS[source_id]().search(cleaned_query)

    articles = []
    with ThreadPoolExecutor(max_workers=len(selected_sources)) as executor:
        for source_articles in executor.map(_search_source, selected_sources):
            articles.extend(source_articles)
    return articles
