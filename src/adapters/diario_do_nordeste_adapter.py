import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode, urljoin

from bs4 import BeautifulSoup
from markdownify import markdownify
from pydantic import ValidationError

from src.adapters.scraper_news_adapter import ScraperNewsAdapter
from src.schemas.news import NewsArticle

SEARCH_URL = "https://diariodonordeste.verdesmares.com.br/busca"
_BRAZIL_TIMEZONE = timezone(timedelta(hours=-3))
_PORTUGUESE_MONTHS = {
    "janeiro": 1,
    "fevereiro": 2,
    "março": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}


class DiarioDoNordesteAdapter(ScraperNewsAdapter):
    def search(self, query: str) -> list[NewsArticle]:
        html = self._fetch_html(
            f"{SEARCH_URL}?{urlencode({'q': query})}",
            f"search Diário do Nordeste for {query!r}",
        )
        main = BeautifulSoup(html, "html.parser").find("main")
        if main is None:
            raise RuntimeError("Search results page has no <main> element")

        articles = []
        for card in main.select("div.flex.flex-col.gap-2"):
            headline = card.find("h2")
            if headline is None or not headline.get_text(strip=True):
                continue

            headline_link = headline.find_parent("a", href=True)
            if headline_link is None:
                raise RuntimeError("A Diário do Nordeste search result has no URL")
            article_url = urljoin(SEARCH_URL, str(headline_link["href"]))

            summary = next(
                (
                    link.get_text(" ", strip=True)
                    for link in card.find_all("a", href=True)
                    if link is not headline_link
                    and urljoin(SEARCH_URL, str(link["href"])) == article_url
                    and link.get_text(strip=True)
                ),
                None,
            )
            paragraphs = [
                (node, node.get_text(" ", strip=True))
                for node in card.find_all("p")
                if node.get_text(" ", strip=True)
            ]
            publication_text = next(
                (
                    text
                    for _, text in paragraphs
                    if _parse_portuguese_date(text) is not None
                ),
                None,
            )
            if publication_text is None:
                publication_text = next(
                    (
                        text
                        for node, text in paragraphs
                        if "font-bold" not in node.get("class", [])
                    ),
                    None,
                )
            if publication_text is None:
                raise RuntimeError(
                    "Search result "
                    f"{headline.get_text(' ', strip=True)!r} "
                    "has no publication date"
                )
            published_at = _parse_portuguese_date(publication_text) or publication_text

            try:
                articles.append(
                    NewsArticle(
                        title=headline.get_text(" ", strip=True),
                        url=article_url,
                        published_at=published_at,
                        summary=summary,
                    )
                )
            except ValidationError as error:
                raise RuntimeError(
                    f"Invalid Diário do Nordeste search result: {error}"
                ) from error
        return articles

    def get_article(self, url: str) -> str:
        html = self._fetch_html(url, f"fetch Diário do Nordeste article {url!r}")
        soup = BeautifulSoup(html, "html.parser")

        article_section = soup.find("section", attrs={"articlepreview": True})
        if article_section is None:
            raise RuntimeError(
                "Diário do Nordeste article page has no articlepreview section"
            )

        title_element = article_section.select_one("h1.articleHeading") or (
            article_section.find("h1")
        )
        title = title_element.get_text(" ", strip=True) if title_element else ""
        if not title:
            raise RuntimeError("Diário do Nordeste article page has no title")

        lead_element = article_section.select_one("p.articleLead")
        lead = (
            lead_element.get_text(" ", strip=True)
            if lead_element is not None
            else ""
        )

        metadata_lines = _extract_metadata_lines(title_element)

        content = article_section.select_one("div.articleContent")
        if content is None:
            raise RuntimeError("Diário do Nordeste article page has no main content")

        for ignored in content.find_all(attrs={"aria-label": "Publicidade"}):
            ignored.decompose()
        for noise in content.find_all(["script", "style", "noscript"]):
            noise.decompose()

        body_markdown = _normalize_markdown(
            markdownify(str(content), heading_style="ATX")
        )
        if not body_markdown:
            raise RuntimeError(
                "Diário do Nordeste article page has empty main content"
            )

        sections = [f"# {title}"]
        if lead:
            sections.append(lead)
        sections.extend(metadata_lines)
        sections.append(body_markdown)
        return "\n\n".join(sections)


def _parse_portuguese_date(value: str) -> datetime | None:
    match = re.search(
        r"\b(\d{1,2})\s+de\s+([a-zçã]+)\s+de\s+(\d{4})\b",
        value,
        flags=re.IGNORECASE,
    )
    if match is None:
        return None

    month = _PORTUGUESE_MONTHS.get(match.group(2).casefold())
    if month is None:
        return None
    try:
        return datetime(
            int(match.group(3)),
            month,
            int(match.group(1)),
            tzinfo=_BRAZIL_TIMEZONE,
        )
    except ValueError:
        return None


def _extract_metadata_lines(title_element) -> list[str]:
    title_block = title_element.parent
    header_column = title_block.parent if title_block is not None else None
    if header_column is None:
        return []

    sibling_divs = [
        child
        for child in header_column.find_all("div", recursive=False)
        if child is not title_block
    ]
    if not sibling_divs:
        return []

    metadata_container = sibling_divs[0]
    inner_divs = metadata_container.find_all("div", recursive=False)
    lines = []
    for div in inner_divs:
        text = re.sub(r"\s+", " ", div.get_text(" ", strip=True)).strip()
        if text:
            lines.append(text)
    return lines


def _normalize_markdown(text: str) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
