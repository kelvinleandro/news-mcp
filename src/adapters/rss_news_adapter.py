import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.error import URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from pydantic import ValidationError

from src.schemas.news import NewsArticle
from src.schemas.source import NewsSource

MAX_NEWS_ITEMS = 20
FEED_TIMEOUT_SECONDS = 15

_PORTUGUESE_WEEKDAYS = {
    "seg": "Mon",
    "ter": "Tue",
    "qua": "Wed",
    "qui": "Thu",
    "sex": "Fri",
    "sab": "Sat",
    "sáb": "Sat",
    "dom": "Sun",
}

_PORTUGUESE_MONTHS = {
    "jan": "Jan",
    "janeiro": "Jan",
    "fev": "Feb",
    "fevereiro": "Feb",
    "mar": "Mar",
    "março": "Mar",
    "abr": "Apr",
    "abril": "Apr",
    "mai": "May",
    "maio": "May",
    "jun": "Jun",
    "junho": "Jun",
    "jul": "Jul",
    "julho": "Jul",
    "ago": "Aug",
    "agosto": "Aug",
    "set": "Sep",
    "setembro": "Sep",
    "out": "Oct",
    "outubro": "Oct",
    "nov": "Nov",
    "novembro": "Nov",
    "dez": "Dec",
    "dezembro": "Dec",
}


class RssNewsAdapter:
    def __init__(self, source: NewsSource) -> None:
        self.source = source

    def get_latest_news(self) -> list[NewsArticle]:
        request = Request(
            str(self.source.rss_url),
            headers={
                "Accept": "application/rss+xml, application/xml, text/xml",
                "User-Agent": "news-mcp/0.1.0",
            },
        )
        try:
            with urlopen(request, timeout=FEED_TIMEOUT_SECONDS) as response:
                feed_content = response.read()
                response_headers = getattr(response, "headers", None)
                feed_encoding = (
                    response_headers.get_content_charset()
                    if response_headers is not None
                    else None
                )
        except (URLError, TimeoutError, OSError) as error:
            raise RuntimeError(
                f"Unable to fetch the RSS feed for source '{self.source.id}': {error}"
            ) from error

        try:
            parser = (
                ElementTree.XMLParser(encoding=feed_encoding)
                if feed_encoding
                else None
            )
            root = ElementTree.fromstring(feed_content, parser=parser)
        except ElementTree.ParseError as error:
            raise RuntimeError(
                f"Invalid XML in the RSS feed for source '{self.source.id}': {error}"
            ) from error
        except LookupError as error:
            raise RuntimeError(
                f"Unsupported text encoding in the RSS feed for source '{self.source.id}': {error}"
            ) from error

        if self.source.rss_format == "news_sitemap":
            articles = self._parse_news_sitemap(root)
        else:
            articles = self._parse_rss(root)

        articles.sort(key=_published_at_for_sort, reverse=True)
        return articles[:MAX_NEWS_ITEMS]

    def _parse_rss(self, root: ElementTree.Element) -> list[NewsArticle]:
        channel = next(
            (
                element
                for element in root.iter()
                if _local_name(element.tag) == "channel"
            ),
            None,
        )
        if channel is None:
            raise ValueError(f"RSS channel not found for source '{self.source.id}'")

        articles = []
        for index, item in enumerate(channel, start=1):
            if _local_name(item.tag) != "item":
                continue
            summary = _child_text(item, "subtitle")
            if not summary and self.source.id == "metropoles":
                summary = _child_text(item, "description")
            articles.append(
                _make_article(
                    source_id=self.source.id,
                    index=index,
                    title=_child_text(item, "title"),
                    url=_child_text(item, "link"),
                    publication_date=_child_text(item, "pubDate"),
                    summary=summary,
                )
            )
        return articles

    def _parse_news_sitemap(self, root: ElementTree.Element) -> list[NewsArticle]:
        articles = []
        for index, url_element in enumerate(root.iter(), start=1):
            if _local_name(url_element.tag) != "url":
                continue
            news_element = next(
                (child for child in url_element if _local_name(child.tag) == "news"),
                None,
            )
            if news_element is None:
                continue
            articles.append(
                _make_article(
                    source_id=self.source.id,
                    index=index,
                    title=_descendant_text(news_element, "title"),
                    url=_child_text(url_element, "loc"),
                    publication_date=_descendant_text(news_element, "publication_date"),
                )
            )
        return articles


def _make_article(
    source_id: str,
    index: int,
    title: str | None,
    url: str | None,
    publication_date: str | None,
    summary: str | None = None,
) -> NewsArticle:
    if not title:
        raise ValueError(f"News item {index} from '{source_id}' has no title")
    if not url:
        raise ValueError(f"News item {index} from '{source_id}' has no URL")
    if not publication_date:
        raise ValueError(
            f"News item {index} from '{source_id}' has no publication date"
        )

    try:
        published_at = _parse_publication_date(publication_date)
    except ValueError as error:
        raise ValueError(
            f"News item {index} from '{source_id}' has an invalid publication date: {error}"
        ) from error

    try:
        return NewsArticle(
            title=title,
            url=url,
            published_at=published_at,
            summary=summary or None,
        )
    except ValidationError as error:
        raise ValueError(
            f"News item {index} from '{source_id}' contains invalid data: {error}"
        ) from error


def _parse_publication_date(value: str) -> datetime:
    normalized = value.strip()
    try:
        parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError:
        normalized = _translate_portuguese_date(normalized)
        try:
            parsed = parsedate_to_datetime(normalized)
        except (TypeError, ValueError) as error:
            raise ValueError(f"Unsupported publication date: {value!r}") from error

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _published_at_for_sort(article: NewsArticle) -> datetime:
    if not isinstance(article.published_at, datetime):
        raise TypeError("RSS articles must have a datetime publication date")
    return article.published_at


def _translate_portuguese_date(value: str) -> str:
    weekday, separator, remainder = value.partition(",")
    if separator:
        translated_weekday = _PORTUGUESE_WEEKDAYS.get(weekday.strip().lower())
        if translated_weekday is not None:
            value = f"{translated_weekday},{remainder}"

    for portuguese, english in _PORTUGUESE_MONTHS.items():
        value = re.sub(
            rf"(?<!\w){re.escape(portuguese)}(?!\w)",
            english,
            value,
            flags=re.IGNORECASE,
        )
    return value


def _child_text(element: ElementTree.Element, name: str) -> str | None:
    for child in element:
        if _local_name(child.tag) == name:
            return _element_text(child)
    return None


def _descendant_text(element: ElementTree.Element, name: str) -> str | None:
    for child in element.iter():
        if child is not element and _local_name(child.tag) == name:
            return _element_text(child)
    return None


def _element_text(element: ElementTree.Element) -> str:
    return "".join(element.itertext()).strip()


def _local_name(tag: str) -> str:
    return tag.rsplit("}", maxsplit=1)[-1]
