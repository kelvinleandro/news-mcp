import re
from typing import Literal

from bs4 import BeautifulSoup
from markdownify import markdownify

from src.adapters.globo_search_adapter import GloboSearchAdapter, _clean_text

SEARCH_URL = "https://g1.globo.com/busca/"
G1SourceId = Literal["g1", "g1_ce"]
_CEARA_PATH_PREFIX = "/ce/ceara/"


class G1Adapter(GloboSearchAdapter):
    search_url = SEARCH_URL
    source_name = "G1"

    def __init__(self, source_id: G1SourceId) -> None:
        self.source_id = source_id
        self.allowed_path_prefix = (
            _CEARA_PATH_PREFIX if source_id == "g1_ce" else None
        )

    def get_article(self, url: str) -> str:
        html = self._fetch_html(url, f"fetch G1 article {url!r}")
        soup = BeautifulSoup(html, "html.parser")

        header = soup.select_one(".mc-article-header")
        if header is None:
            raise RuntimeError("G1 article page has no mc-article-header")

        title_element = header.find("h1")
        title = _clean_text(title_element) if title_element is not None else ""
        if not title:
            raise RuntimeError("G1 article page has no title")

        subtitle_element = header.find("h2")
        subtitle = (
            _clean_text(subtitle_element) if subtitle_element is not None else ""
        )

        author_element = header.select_one(".content-publication-data__from")
        author = _clean_text(author_element) if author_element is not None else ""

        date_element = header.select_one(".content-publication-data__updated") or (
            header.find("time")
        )
        published_text = (
            _clean_text(date_element) if date_element is not None else ""
        )

        body = soup.select_one(".mc-article-body")
        if body is None:
            raise RuntimeError("G1 article page has no mc-article-body")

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
            raise RuntimeError("G1 article page has empty main content")

        sections = [f"# {title}"]
        if subtitle:
            sections.append(subtitle)
        if author:
            sections.append(author)
        if published_text:
            sections.append(published_text)
        sections.append(body_markdown)
        return "\n\n".join(sections)


def _normalize_markdown(text: str) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
