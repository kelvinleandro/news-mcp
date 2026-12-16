from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from pydantic import ValidationError

from src.adapters.scraper_news_adapter import ScraperNewsAdapter
from src.schemas.news import NewsArticle

SEARCH_URL = "https://www.cnnbrasil.com.br/"
_BRAZIL_TIMEZONE = timezone(timedelta(hours=-3))


class CnnBrasilAdapter(ScraperNewsAdapter):
    def search(self, query: str) -> list[NewsArticle]:
        search_url = f"{SEARCH_URL}?{urlencode({'search': query, 'orderby': 'date', 'order': 'desc'})}"
        html = self._fetch_html(
            search_url, f"search CNN Brasil for {query!r}"
        )
        article_list = BeautifulSoup(html, "html.parser").find(
            "ul", attrs={"data-section": "article_list"}
        )
        if article_list is None:
            raise RuntimeError("CNN Brasil search page has no article list")

        articles = []
        for item in article_list.find_all("li", recursive=False):
            figure = item.find("figure")
            figcaption = figure.find("figcaption") if figure is not None else None
            headline = figcaption.find("h2") if figcaption is not None else None
            headline_link = (
                headline.find("a", href=True) if headline is not None else None
            )
            if headline_link is None:
                continue

            title = headline_link.get_text(" ", strip=True)
            article_url = str(headline_link["href"])
            time_element = figcaption.find("time") if figcaption is not None else None
            if time_element is None:
                raise RuntimeError(
                    f"CNN Brasil search result {title!r} has no publication date"
                )

            date_value = time_element.get("datetime")
            if not isinstance(date_value, str) or not date_value.strip():
                date_value = time_element.get_text(" ", strip=True)
            published_at = _parse_publication_date(date_value)
            if published_at is None:
                raise RuntimeError(
                    f"CNN Brasil search result {title!r} has no publication date"
                )

            try:
                articles.append(
                    NewsArticle(
                        title=title,
                        url=article_url,
                        published_at=published_at,
                    )
                )
            except ValidationError as error:
                raise RuntimeError(
                    f"Invalid CNN Brasil search result: {error}"
                ) from error
        return articles

    def get_article(self, url: str) -> str:
        return ""


def _parse_publication_date(value: str) -> datetime | str | None:
    if not value:
        return None
    try:
        published_at = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return value.strip() or None

    if published_at.tzinfo is None:
        return published_at.replace(tzinfo=_BRAZIL_TIMEZONE)
    return published_at
