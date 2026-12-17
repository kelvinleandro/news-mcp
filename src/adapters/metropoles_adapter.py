import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode, urlsplit

from bs4 import BeautifulSoup, Tag
from markdownify import markdownify
from playwright.sync_api import (
    Error as PlaywrightError,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)
from pydantic import ValidationError

from src.adapters.scraper_news_adapter import ScraperNewsAdapter
from src.schemas.news import NewsArticle

SEARCH_URL = "https://www.metropoles.com/search"
PAGE_LOAD_TIMEOUT_MS = 30_000
RESULTS_TIMEOUT_MS = 20_000
_BRAZIL_TIMEZONE = timezone(timedelta(hours=-3))
_PORTUGUESE_MONTHS = {
    "jan": 1,
    "janeiro": 1,
    "fev": 2,
    "fevereiro": 2,
    "mar": 3,
    "março": 3,
    "abr": 4,
    "abril": 4,
    "mai": 5,
    "maio": 5,
    "jun": 6,
    "junho": 6,
    "jul": 7,
    "julho": 7,
    "ago": 8,
    "agosto": 8,
    "set": 9,
    "setembro": 9,
    "out": 10,
    "outubro": 10,
    "nov": 11,
    "novembro": 11,
    "dez": 12,
    "dezembro": 12,
}


class MetropolesAdapter(ScraperNewsAdapter):
    def search(self, query: str) -> list[NewsArticle]:
        search_url = f"{SEARCH_URL}?{urlencode({'q': query})}"
        html = self._fetch_rendered_html(
            search_url,
            "div.gsc-expansionArea div.gsc-result, div.gs-no-results-result",
            f"search Metrópoles for {query!r}",
        )
        expansion_area = BeautifulSoup(html, "html.parser").select_one(
            "div.gsc-expansionArea"
        )
        if expansion_area is None:
            raise RuntimeError("Metrópoles search page has no results area")

        articles = []
        for result in expansion_area.select("div.gsc-result"):
            title_link = result.select_one(
                "div.gsc-thumbnail-inside a.gs-title[href]"
            ) or result.select_one("a.gs-title[href]")
            if title_link is None:
                continue

            article_url = str(
                title_link.get("data-ctorig") or title_link["href"]
            ).strip()
            if not article_url or urlsplit(article_url).path.startswith("/author/"):
                continue

            title = _clean_text(title_link)
            if not title:
                continue

            snippet_element = result.select_one("div.gs-snippet")
            snippet_text = (
                _clean_text(snippet_element) if snippet_element is not None else ""
            )
            published_at, summary = _split_snippet_date(snippet_text)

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
                    f"Invalid Metrópoles search result: {error}"
                ) from error
        return articles

    def get_article(self, url: str) -> str:
        html = self._fetch_rendered_html(
            url,
            'article div[class*="conteudoNoticia_conteudoNoticia"]',
            f"fetch Metrópoles article {url!r}",
        )
        soup = BeautifulSoup(html, "html.parser")

        body = soup.select_one(
            'article div[class*="conteudoNoticia_conteudoNoticia"]'
        )
        if body is None:
            raise RuntimeError("Metrópoles article page has no main content")

        article = body.find_parent("article") or soup.find("article")
        header = article.find("header") if article is not None else soup.find("header")
        if header is None:
            raise RuntimeError("Metrópoles article page has no article header")

        title_element = header.find("h1")
        title = _clean_text(title_element) if title_element is not None else ""
        if not title:
            raise RuntimeError("Metrópoles article page has no title")

        subtitle_element = header.find("h2")
        subtitle = (
            _clean_text(subtitle_element) if subtitle_element is not None else ""
        )

        author_element = header.find("a", attrs={"rel": "author"})
        author = _clean_text(author_element) if author_element is not None else ""

        published_text = ""
        if author_element is not None and author_element.parent is not None:
            date_element = author_element.parent.find_next_sibling("div")
            if date_element is not None:
                published_text = _clean_text(date_element)

        for ignored in body.select(
            '[aria-label="Publicidade"], [data-gtm-action="share"], '
            '[class*="publicidade"], [class*="Publicidade"], [class*="advertising"]'
        ):
            ignored.decompose()
        for noise in body.find_all(["script", "style", "noscript"]):
            noise.decompose()

        body_markdown = _normalize_markdown(
            markdownify(str(body), heading_style="ATX")
        )
        if not body_markdown:
            raise RuntimeError("Metrópoles article page has empty main content")

        sections = [f"# {title}"]
        if subtitle:
            sections.append(subtitle)
        if author:
            sections.append(author)
        if published_text:
            sections.append(published_text)
        sections.append(body_markdown)
        return "\n\n".join(sections)

    @staticmethod
    def _fetch_rendered_html(url: str, selector: str, purpose: str) -> str:
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                try:
                    page = browser.new_page()
                    page.goto(
                        url,
                        wait_until="domcontentloaded",
                        timeout=PAGE_LOAD_TIMEOUT_MS,
                    )
                    page.locator(selector).first.wait_for(
                        state="attached",
                        timeout=RESULTS_TIMEOUT_MS,
                    )
                    return page.content()
                finally:
                    browser.close()
        except PlaywrightTimeoutError as error:
            raise RuntimeError(f"Timed out waiting to {purpose}") from error
        except PlaywrightError as error:
            raise RuntimeError(f"Unable to render page to {purpose}: {error}") from error


def _split_snippet_date(snippet: str) -> tuple[datetime | str | None, str]:
    if not snippet:
        return None, ""

    relative_match = re.match(
        r"^(há\s+\d+\s+[^\s.…]+)\s*(?:\.{3}|…)\s*(.*)$",
        snippet,
        flags=re.IGNORECASE,
    )
    if relative_match is not None:
        return relative_match.group(1), _strip_leading_ellipsis(relative_match.group(2))

    pt_date_match = re.match(
        r"^(\d{1,2})\s+de\s+([a-zçã]+)\.?\s+de\s+(\d{4})\s*(?:\.{3}|…)\s*(.*)$",
        snippet,
        flags=re.IGNORECASE,
    )
    if pt_date_match is not None:
        month = _PORTUGUESE_MONTHS.get(pt_date_match.group(2).casefold())
        if month is not None:
            try:
                published_at = datetime(
                    int(pt_date_match.group(3)),
                    month,
                    int(pt_date_match.group(1)),
                    tzinfo=_BRAZIL_TIMEZONE,
                )
                return published_at, _strip_leading_ellipsis(pt_date_match.group(4))
            except ValueError:
                pass

    slash_date_match = re.match(
        r"^(\d{1,2})/(\d{1,2})/(\d{4})\s*(?:\.{3}|…)\s*(.*)$",
        snippet,
    )
    if slash_date_match is not None:
        try:
            published_at = datetime(
                int(slash_date_match.group(3)),
                int(slash_date_match.group(2)),
                int(slash_date_match.group(1)),
                tzinfo=_BRAZIL_TIMEZONE,
            )
            return published_at, _strip_leading_ellipsis(slash_date_match.group(4))
        except ValueError:
            pass

    return None, snippet


def _strip_leading_ellipsis(text: str) -> str:
    return re.sub(r"^(?:\.{3}|…)\s*", "", text).strip()


def _clean_text(element: Tag) -> str:
    collapsed = re.sub(r"\s+", " ", element.get_text()).strip()
    return re.sub(r"\s+([,.!?;:])", r"\1", collapsed)


def _normalize_markdown(text: str) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
