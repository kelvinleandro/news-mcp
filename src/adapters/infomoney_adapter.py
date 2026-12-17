import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from markdownify import markdownify
from pydantic import ValidationError

from src.adapters.scraper_news_adapter import ScraperNewsAdapter
from src.schemas.news import NewsArticle

SEARCH_API_URL = "https://www.infomoney.com.br/wp-json/wp/v2/posts"
MAX_RESULTS = 25
_BRAZIL_TIMEZONE = timezone(timedelta(hours=-3))


class InfoMoneyAdapter(ScraperNewsAdapter):
    def search(self, query: str) -> list[NewsArticle]:
        params = urlencode(
            {
                "per_page": MAX_RESULTS,
                "orderby": "modified",
                "order": "desc",
                "search": query,
                "status": "publish",
                "context": "view",
            }
        )
        payload = self._fetch_json(
            f"{SEARCH_API_URL}?{params}",
            f"search InfoMoney for {query!r}",
        )
        if not isinstance(payload, list):
            raise RuntimeError("InfoMoney search response is not a list")

        articles = []
        for item in payload:
            if not isinstance(item, dict):
                continue

            raw_title = (
                item["title"].get("rendered")
                if isinstance(item.get("title"), dict)
                else None
            )
            title = _clean_html(raw_title)
            if not title:
                continue

            article_url = item.get("link")
            if not isinstance(article_url, str) or not article_url.strip():
                raise RuntimeError(
                    f"InfoMoney search result {title!r} has no article URL"
                )

            raw_date = item.get("date") or item.get("modified")
            published_at = (
                _parse_publication_date(raw_date)
                if isinstance(raw_date, str)
                else None
            )
            if published_at is None:
                raise RuntimeError(
                    f"InfoMoney search result {title!r} has no publication date"
                )

            raw_excerpt = (
                item["excerpt"].get("rendered")
                if isinstance(item.get("excerpt"), dict)
                else None
            )
            summary = _clean_html(raw_excerpt)

            try:
                articles.append(
                    NewsArticle(
                        title=title,
                        url=article_url.strip(),
                        published_at=published_at,
                        summary=summary or None,
                    )
                )
            except ValidationError as error:
                raise RuntimeError(
                    f"Invalid InfoMoney search result: {error}"
                ) from error
        return articles

    def get_article(self, url: str) -> str:
        html = self._fetch_html(url, f"fetch InfoMoney article {url!r}")
        soup = BeautifulSoup(html, "html.parser")

        title_block = soup.find(attrs={"data-ds-component": "article-title"})
        title_element = (
            title_block.find("h1") if title_block is not None else soup.find("h1")
        )
        title = _clean_element_text(title_element)
        if not title:
            raise RuntimeError("InfoMoney article page has no title")

        subtitle = ""
        if title_element is not None:
            subtitle_element = title_element.find_next_sibling("div")
            if subtitle_element is not None:
                subtitle = _clean_element_text(subtitle_element)

        author_block = soup.find(attrs={"data-ds-component": "author-small"})
        metadata = _clean_element_text(author_block)

        body = soup.find("article", attrs={"data-ds-component": "article"}) or (
            soup.select_one("article.im-article")
        )
        if body is None:
            raise RuntimeError("InfoMoney article page has no main content")

        for ignored in body.select(
            '[data-ds-component="ad"], [data-ds-component="youtube-lazy-embed"], '
            '.cta-middle, [aria-label="Publicidade"]'
        ):
            ignored.decompose()
        for noise in body.find_all(["script", "style", "noscript"]):
            noise.decompose()

        body_markdown = _normalize_markdown(
            markdownify(str(body), heading_style="ATX")
        )
        if not body_markdown:
            raise RuntimeError("InfoMoney article page has empty main content")

        sections = [f"# {title}"]
        if subtitle:
            sections.append(subtitle)
        if metadata:
            sections.append(metadata)
        sections.append(body_markdown)
        return "\n\n".join(sections)


def _parse_publication_date(value: str) -> datetime | str | None:
    normalized = value.strip()
    if not normalized:
        return None

    try:
        published_at = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError:
        return normalized

    if published_at.tzinfo is None:
        return published_at.replace(tzinfo=_BRAZIL_TIMEZONE)
    return published_at


def _clean_html(value: str | None) -> str:
    if not isinstance(value, str) or not value.strip():
        return ""
    text = BeautifulSoup(value, "html.parser").get_text(" ", strip=True)
    collapsed = re.sub(r"\s+", " ", text)
    return re.sub(r"\s+([,.!?;:])", r"\1", collapsed)


def _clean_element_text(element) -> str:
    if element is None:
        return ""
    collapsed = re.sub(r"\s+", " ", element.get_text(" ", strip=True))
    return re.sub(r"\s+([,.!?;:])", r"\1", collapsed)


def _normalize_markdown(text: str) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
