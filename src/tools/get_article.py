from src.services.article_service import get_article as fetch_article


def get_article(url: str) -> str:
    """Extract the full content of a news article as Markdown.

    Returns a Markdown string containing the article's title, subtitle and
    publication date when available, followed by the main body content.

    Fails if the URL is invalid, its portal does not support article extraction
    yet, or the article page cannot be fetched or parsed.

    Args:
        url: Full HTTP(S) URL of the news article to extract.
    """
    return fetch_article(url)
