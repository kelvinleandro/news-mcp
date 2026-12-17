from fastmcp import FastMCP

from src.tools.get_article import get_article
from src.tools.get_latest_news import get_latest_news
from src.tools.list_sources import list_sources
from src.tools.search_news import search_news

mcp = FastMCP("news-mcp")
mcp.add_tool(list_sources)
mcp.add_tool(get_latest_news)
mcp.add_tool(search_news)
mcp.add_tool(get_article)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
