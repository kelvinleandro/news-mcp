from abc import ABC, abstractmethod
from urllib.error import URLError
from urllib.request import Request, urlopen

from src.schemas.news import NewsArticle

HTTP_TIMEOUT_SECONDS = 15


class ScraperNewsAdapter(ABC):
    """Base contract for source-specific adapters that scrape news websites."""

    def _fetch_html(self, url: str, purpose: str) -> str:
        request = Request(
            url,
            headers={
                "Accept": "text/html",
                "User-Agent": "news-mcp/0.1.0",
            },
        )
        try:
            with urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:
                return response.read().decode(
                    response.headers.get_content_charset() or "utf-8"
                )
        except (URLError, TimeoutError, OSError, UnicodeError) as error:
            raise RuntimeError(f"Unable to fetch {purpose}: {error}") from error

    @abstractmethod
    def search(self, query: str) -> list[NewsArticle]:
        """Search this source's website for news matching a query."""
        ...

    @abstractmethod
    def get_article(self, url: str) -> str:
        """Extract an article's main content as Markdown."""
        ...
