from fastmcp import FastMCP

from src.tools.list_sources import list_sources

mcp = FastMCP("news-mcp")
mcp.add_tool(list_sources)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
