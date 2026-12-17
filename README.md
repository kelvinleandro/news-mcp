# News MCP

An [MCP (Model Context Protocol)](https://modelcontextprotocol.io/) server built with [FastMCP](https://github.com/PrefectHQ/fastmcp) for querying Brazilian news portals. It lets AI assistants discover supported portals, fetch the latest headlines from RSS and news-sitemap feeds, and search articles across multiple portals in parallel.

<!-- NEWS_SOURCES_START -->

## News sources

| Name | Website |
| --- | --- |
| Diário do Nordeste | [https://diariodonordeste.verdesmares.com.br/](https://diariodonordeste.verdesmares.com.br/) |
| G1 Ceará | [https://g1.globo.com/ce/ceara/](https://g1.globo.com/ce/ceara/) |
| G1 | [https://g1.globo.com/](https://g1.globo.com/) |
| Folha de S.Paulo | [https://www.folha.uol.com.br/](https://www.folha.uol.com.br/) |
| Metrópoles | [https://www.metropoles.com/](https://www.metropoles.com/) |
| CNN Brasil | [https://www.cnnbrasil.com.br/](https://www.cnnbrasil.com.br/) |
| Valor Econômico | [https://valor.globo.com/](https://valor.globo.com/) |
| InfoMoney | [https://www.infomoney.com.br/](https://www.infomoney.com.br/) |

<!-- NEWS_SOURCES_END -->

<!-- NEWS_TOOLS_START -->

## Tools

| Tool | Description |
| --- | --- |
| `list_sources` | List the news sources available to this server.<br><br>Returns each supported source with its stable `id` and display `name`. Pass a returned ID to tools that require a source. |
| `get_latest_news` | Fetch the latest news from one supported source.<br><br>Returns up to 20 items, newest first. Each item includes its title, URL, publication date in ISO 8601 format, and summary when available.<br><br>Fails if `source_id` is unsupported or if the source feed cannot be fetched or parsed. |
| `search_news` | Search news across selected sources in parallel.<br><br>Returns matching items with title, URL, publication date (ISO 8601 or relative text when available), and summary when available.<br><br>Fails if the query is empty, no source IDs are provided, a source is unsupported, or a search page cannot be fetched or parsed. |
| `get_article` | Extract the full content of a news article as Markdown.<br><br>Returns a Markdown string containing the article's title, subtitle and publication date when available, followed by the main body content.<br><br>Fails if the URL is invalid, its portal does not support article extraction yet, or the article page cannot be fetched or parsed. |

<!-- NEWS_TOOLS_END -->

## Requirements & Setup

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)

Install dependencies and download Chromium once (used by Playwright for client-rendered search pages on G1, G1 Ceará, Valor Econômico, and Metrópoles):

```bash
uv sync
uv run playwright install chromium
```

## Run

Start the MCP server over stdio:

```bash
uv run python -m src.server
```

### MCP client configuration

To connect an MCP client (such as Claude Desktop, Cursor, or another MCP-compatible host), point it to this project directory:

```json
{
  "mcpServers": {
    "news-mcp": {
      "command": "uv",
      "args": ["--directory", "/path/to/news-mcp", "run", "python", "-m", "src.server"]
    }
  }
}
```

## Test with MCP Inspector

From the project root, run:

```bash
uv run fastmcp dev inspector --module src.server
```

This starts the server in development mode and opens the local MCP Inspector UI so you can inspect schemas and invoke tools (`list_sources`, `get_latest_news`, `search_news`) interactively. Stop it with `Ctrl+C`.

## Architecture

```text
src/
├── server.py          # FastMCP server entrypoint and tool registration
├── tools/             # MCP tool wrappers returning JSON-serializable dicts
├── services/          # Source registry, latest-news service, parallel search service
├── adapters/          # Feed adapter (RSS / News Sitemap) and portal-specific search adapters
└── schemas/           # Pydantic models (NewsSource, NewsArticle, SourceId)
scripts/
└── update_readme.py   # Regenerates the News sources and Tools tables in README.md
tests/                 # Unit tests for tools and adapters
```

- **Latest news (`RssNewsAdapter`)**: Fetches RSS 2.0 and Google News Sitemap feeds, normalizes Portuguese and ISO/RFC publication dates, and returns up to 20 items sorted newest first.
- **Search (`ScraperNewsAdapter`)**: Defines the abstract interface (`search` and `get_article`) for source-specific adapters. Portals with server-rendered HTML or JSON APIs (Diário do Nordeste, CNN Brasil, Folha de S.Paulo, InfoMoney) are fetched directly over HTTP, while JavaScript-rendered search pages (G1, G1 Ceará, Valor Econômico, Metrópoles) use headless Chromium via Playwright. Multi-source searches run concurrently using `ThreadPoolExecutor`.
- **Article extraction**: `ScraperNewsAdapter.get_article` is reserved for future full-article Markdown extraction.

## Development

Run the unit test suite:

```bash
uv run python -m unittest discover -s tests -v
```

Regenerate the `News sources` and `Tools` tables in `README.md` after adding sources or editing tool docstrings:

```bash
uv run python scripts/update_readme.py
```

A GitHub Actions workflow (`.github/workflows/update-readme.yml`) also runs this script automatically on pushes to `main` that modify `src/services/source_service.py` or `src/tools/*`.
