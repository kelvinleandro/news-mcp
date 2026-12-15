from abc import ABC, abstractmethod

from src.schemas.news import NewsArticle


class ScraperNewsAdapter(ABC):
    """Base contract for source-specific adapters that scrape news websites."""

    @abstractmethod
    def search(self, query: str) -> list[NewsArticle]:
        """Search this source's website for news matching a query."""
        ...

    @abstractmethod
    def get_article(self, url: str) -> str:
        """Extract an article's main content as Markdown."""
        ...
