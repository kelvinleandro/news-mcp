from collections.abc import Callable
from functools import partial
from urllib.parse import urlsplit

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

_ARTICLE_ADAPTERS: dict[str, Callable[[], ScraperNewsAdapter]] = {
    "cnnbrasil.com.br": CnnBrasilAdapter,
    "diariodonordeste.verdesmares.com.br": DiarioDoNordesteAdapter,
    "folha.uol.com.br": FolhaSPauloAdapter,
    "g1.globo.com": partial(G1Adapter, "g1"),
    "infomoney.com.br": InfoMoneyAdapter,
    "metropoles.com": MetropolesAdapter,
    "valor.globo.com": ValorEconomicoAdapter,
}


def get_article(url: str) -> str:
    cleaned_url = url.strip()
    parsed = urlsplit(cleaned_url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"Invalid article URL: {url!r}")

    hostname = parsed.hostname.casefold()
    adapter_factory = next(
        (
            factory
            for domain, factory in _ARTICLE_ADAPTERS.items()
            if hostname == domain or hostname.endswith(f".{domain}")
        ),
        None,
    )
    if adapter_factory is None:
        raise ValueError(
            f"Article extraction is not implemented for URL host '{hostname}'"
        )

    return adapter_factory().get_article(cleaned_url)
