import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from markdownify import markdownify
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
        html = self._fetch_html(url, f"fetch CNN Brasil article {url!r}")
        soup = BeautifulSoup(html, "html.parser")

        article_header = next(
            (header for header in soup.find_all("header") if header.find("h1") is not None),
            None,
        )
        if article_header is None:
            raise RuntimeError("CNN Brasil article page has no article header")

        title_element = article_header.find("h1")
        title = title_element.get_text(" ", strip=True) if title_element else ""
        if not title:
            raise RuntimeError("CNN Brasil article page has no title")

        subtitle_element = article_header.find("h2")
        subtitle = (
            subtitle_element.get_text(" ", strip=True)
            if subtitle_element is not None
            else ""
        )

        time_element = article_header.find("time")
        published_text = (
            re.sub(r"\s+", " ", time_element.get_text(" ", strip=True))
            if time_element is not None
            else ""
        )

        content = soup.find("div", attrs={"data-single-content": "true"})
        if content is None:
            raise RuntimeError("CNN Brasil article page has no main content")

        for ignored in content.find_all(attrs={"aria-label": "Publicidade"}):
            ignored.decompose()
        for noise in content.find_all(["script", "style", "noscript"]):
            noise.decompose()

        body_markdown = _normalize_markdown(
            markdownify(str(content), heading_style="ATX")
        )
        if not body_markdown:
            raise RuntimeError("CNN Brasil article page has empty main content")

        sections = [f"# {title}"]
        if subtitle:
            sections.append(subtitle)
        if published_text:
            sections.append(published_text)
        sections.append(body_markdown)
        return "\n\n".join(sections)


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


def _normalize_markdown(text: str) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
