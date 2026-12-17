import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode, urljoin

from bs4 import BeautifulSoup, Tag
from markdownify import markdownify
from pydantic import ValidationError

from src.adapters.scraper_news_adapter import ScraperNewsAdapter
from src.schemas.news import NewsArticle

SEARCH_URL = "https://search.folha.uol.com.br/"
_BRAZIL_TIMEZONE = timezone(timedelta(hours=-3))
_PORTUGUESE_MONTHS = {
    "jan": 1,
    "fev": 2,
    "mar": 3,
    "abr": 4,
    "mai": 5,
    "jun": 6,
    "jul": 7,
    "ago": 8,
    "set": 9,
    "out": 10,
    "nov": 11,
    "dez": 12,
}


class FolhaSPauloAdapter(ScraperNewsAdapter):
    def search(self, query: str) -> list[NewsArticle]:
        search_url = f"{SEARCH_URL}?{urlencode({'q': query, 'site': 'todos'})}"
        html = self._fetch_html(
            search_url, f"search Folha de S.Paulo for {query!r}"
        )
        results_list = BeautifulSoup(html, "html.parser").find(
            "ol", class_="u-list-unstyled", attrs={"data-list": True}
        )
        if results_list is None:
            raise RuntimeError("Folha de S.Paulo search page has no results list")

        articles = []
        for item in results_list.find_all("li", recursive=False):
            title_element = item.select_one("h2.c-headline__title")
            if title_element is None:
                continue

            title = _clean_text(title_element)
            if not title:
                continue

            title_link = title_element.find_parent("a", href=True)
            if title_link is None:
                raise RuntimeError(
                    f"Folha de S.Paulo search result {title!r} has no article URL"
                )
            article_url = urljoin(SEARCH_URL, str(title_link["href"]))

            standfirst = item.select_one("p.c-headline__standfirst")
            summary = _clean_text(standfirst) if standfirst is not None else None

            time_element = item.select_one("time.c-headline__dateline")
            if time_element is None:
                raise RuntimeError(
                    f"Folha de S.Paulo search result {title!r} has no publication date"
                )

            date_value = time_element.get("datetime")
            if not isinstance(date_value, str) or not date_value.strip():
                date_value = time_element.get_text(" ", strip=True)
            published_at = _parse_publication_date(date_value)
            if published_at is None:
                raise RuntimeError(
                    f"Folha de S.Paulo search result {title!r} has no publication date"
                )

            try:
                articles.append(
                    NewsArticle(
                        title=title,
                        url=article_url,
                        published_at=published_at,
                        summary=summary or None,
                    )
                )
            except ValidationError as error:
                raise RuntimeError(
                    f"Invalid Folha de S.Paulo search result: {error}"
                ) from error
        return articles

    def get_article(self, url: str) -> str:
        html = self._fetch_html(url, f"fetch Folha de S.Paulo article {url!r}")
        soup = BeautifulSoup(html, "html.parser")

        title_element = soup.select_one("h1.c-content-head__title") or soup.find("h1")
        title = _clean_text(title_element) if title_element is not None else ""
        if not title:
            raise RuntimeError("Folha de S.Paulo article page has no title")

        subtitle_element = soup.select_one(
            "h2.c-content-head__subtitle, p.c-content-head__subtitle"
        )
        subtitle = (
            _clean_text(subtitle_element) if subtitle_element is not None else ""
        )

        authors = _extract_authors(soup)

        time_element = soup.select_one("time.c-more-options__published-date") or (
            soup.select_one("article time")
        )
        published_text = (
            _clean_text(time_element) if time_element is not None else ""
        )

        body = soup.select_one("div.c-news__body") or soup.select_one(
            "div.c-news__content"
        )
        if body is None:
            raise RuntimeError("Folha de S.Paulo article page has no main content")

        for ignored in body.select(
            '.c-advertising, .player_dynad_tv, .rs_skip, [aria-label="Publicidade"]'
        ):
            ignored.decompose()
        for noise in body.find_all(["script", "style", "noscript"]):
            noise.decompose()

        body_markdown = _normalize_markdown(
            markdownify(str(body), heading_style="ATX")
        )
        if not body_markdown:
            raise RuntimeError("Folha de S.Paulo article page has empty main content")

        sections = [f"# {title}"]
        if subtitle:
            sections.append(subtitle)
        if authors:
            sections.append(authors)
        if published_text:
            sections.append(published_text)
        sections.append(body_markdown)
        return "\n\n".join(sections)


def _parse_publication_date(value: str) -> datetime | str | None:
    normalized = value.strip()
    if not normalized:
        return None

    try:
        published_at = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError:
        pass
    else:
        if published_at.tzinfo is None:
            return published_at.replace(tzinfo=_BRAZIL_TIMEZONE)
        return published_at

    match = re.search(
        r"\b(\d{1,2})\.([a-zçã]+)\.(\d{4})(?:\s+às\s+(\d{1,2})h(\d{2})?)?\b",
        normalized,
        flags=re.IGNORECASE,
    )
    if match is None:
        return normalized

    month = _PORTUGUESE_MONTHS.get(match.group(2).casefold())
    if month is None:
        return normalized

    hour = int(match.group(4)) if match.group(4) is not None else 0
    minute = int(match.group(5)) if match.group(5) is not None else 0
    try:
        return datetime(
            int(match.group(3)),
            month,
            int(match.group(1)),
            hour,
            minute,
            tzinfo=_BRAZIL_TIMEZONE,
        )
    except ValueError:
        return normalized


def _extract_authors(soup: BeautifulSoup) -> str:
    signature = soup.select_one(".c-signature")
    if signature is None:
        return ""
    author_elements = signature.select(".c-signature__author")
    if author_elements:
        names = [_clean_text(el) for el in author_elements]
        return ", ".join(name for name in names if name)
    return _clean_text(signature)


def _normalize_markdown(text: str) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _clean_text(element: Tag) -> str:
    collapsed = re.sub(r"\s+", " ", element.get_text(" ", strip=True))
    return re.sub(r"\s+([,.!?;:])", r"\1", collapsed)
