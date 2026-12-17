import re
from urllib.parse import parse_qs, urlencode, urlsplit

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

PAGE_LOAD_TIMEOUT_MS = 30_000
RESULTS_TIMEOUT_MS = 20_000


class GloboSearchAdapter(ScraperNewsAdapter):
    search_url: str
    source_name: str
    extra_query_params: dict[str, str] = {}
    allowed_path_prefix: str | None = None

    def search(self, query: str) -> list[NewsArticle]:
        params = {"q": query, **self.extra_query_params}
        search_url = f"{self.search_url}?{urlencode(params)}"
        html = self._fetch_rendered_html(search_url, query)
        results_list = BeautifulSoup(html, "html.parser").find(
            "ul", class_="results__list"
        )
        if results_list is None:
            raise RuntimeError(f"{self.source_name} search page has no results list")

        articles = []
        for item in results_list.find_all("li", recursive=False):
            if "video-widget" in item.get("class", []):
                continue
            container = item.select_one("div.widget--info__text-container")
            if container is None:
                continue

            title_element = container.select_one("div.widget--info__title")
            if title_element is None:
                continue

            title_link = title_element.find_parent("a", href=True)
            if title_link is None:
                raise RuntimeError(
                    f"A {self.source_name} search result has no article URL"
                )
            href = str(title_link["href"])
            article_url = parse_qs(urlsplit(href).query).get("u", [href])[0]
            if (
                self.allowed_path_prefix is not None
                and not urlsplit(article_url).path.startswith(self.allowed_path_prefix)
            ):
                continue

            title = _clean_text(title_element)
            description = container.select_one("p.widget--info__description")
            summary = _clean_text(description) if description is not None else None
            date_element = container.select_one("div.widget--info__meta span")
            published_at = _clean_text(date_element) if date_element else ""
            if not published_at:
                raise RuntimeError(
                    f"{self.source_name} search result {title!r} has no publication date"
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
                    f"Invalid {self.source_name} search result: {error}"
                ) from error
        return articles

    def get_article(self, url: str) -> str:
        html = self._fetch_html(url, f"fetch {self.source_name} article {url!r}")
        soup = BeautifulSoup(html, "html.parser")

        header = (
            soup.select_one(".mc-article-header")
            or soup.select_one(".content-head")
            or soup
        )
        title_element = (
            header.select_one("h1.content-head__title")
            or header.find("h1")
            or soup.select_one("h1.content-head__title")
            or soup.find("h1")
        )
        title = _clean_text(title_element) if title_element is not None else ""
        if not title:
            raise RuntimeError(f"{self.source_name} article page has no title")

        subtitle_element = (
            header.select_one("h2.content-head__subtitle")
            or header.find("h2")
            or soup.select_one("h2.content-head__subtitle")
        )
        subtitle = (
            _clean_text(subtitle_element) if subtitle_element is not None else ""
        )

        author_element = soup.select_one(".content-publication-data__from")
        author = _clean_text(author_element) if author_element is not None else ""

        date_element = soup.select_one(".content-publication-data__updated") or (
            header.find("time")
        )
        published_text = (
            _clean_text(date_element) if date_element is not None else ""
        )

        body = soup.select_one(".mc-article-body")
        if body is None:
            raise RuntimeError(
                f"{self.source_name} article page has no mc-article-body"
            )

        for ignored in body.select(
            '.content-ads, .entities, .share-bar, [aria-label="Publicidade"]'
        ):
            ignored.decompose()
        for noise in body.find_all(["script", "style", "noscript"]):
            noise.decompose()

        body_markdown = _normalize_markdown(
            markdownify(str(body), heading_style="ATX")
        )
        if not body_markdown:
            raise RuntimeError(
                f"{self.source_name} article page has empty main content"
            )

        sections = [f"# {title}"]
        if subtitle:
            sections.append(subtitle)
        if author:
            sections.append(author)
        if published_text:
            sections.append(published_text)
        sections.append(body_markdown)
        return "\n\n".join(sections)

    def _fetch_rendered_html(self, search_url: str, query: str) -> str:
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                try:
                    page = browser.new_page()
                    page.goto(
                        search_url,
                        wait_until="domcontentloaded",
                        timeout=PAGE_LOAD_TIMEOUT_MS,
                    )
                    page.locator("ul.results__list").wait_for(
                        state="attached",
                        timeout=RESULTS_TIMEOUT_MS,
                    )
                    return page.content()
                finally:
                    browser.close()
        except PlaywrightTimeoutError as error:
            raise RuntimeError(
                f"Timed out waiting for {self.source_name} search results for {query!r}"
            ) from error
        except PlaywrightError as error:
            raise RuntimeError(
                f"Unable to render {self.source_name} search results for {query!r}: {error}"
            ) from error


def _clean_text(element: Tag) -> str:
    collapsed = re.sub(r"\s+", " ", element.get_text(" ", strip=True))
    return re.sub(r"\s+([,.!?;:])", r"\1", collapsed)


def _normalize_markdown(text: str) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
