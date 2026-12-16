# News MCP

An MCP server for searching news portals.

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

## Run

Install Chromium once for the G1, Valor Econômico, and Metrópoles search adapters:

```bash
uv run playwright install chromium
```

Then start the server:

```bash
uv run python -m src.server
```

<!-- NEWS_TOOLS_START -->

The server provides these tools:

- `list_sources`: List the news sources available to this server.

Returns each supported source with its stable `id` and display `name`.
Pass a returned ID to tools that require a source.
- `get_latest_news`: Fetch the latest news from one supported source.

Returns up to 20 items, newest first. Each item includes its title, URL,
publication date in ISO 8601 format, and summary when available.

Fails if `source_id` is unsupported or if the source feed cannot be fetched
or parsed.
- `search_news`: Search news across selected sources in parallel.

Returns matching items with title, URL, publication date (ISO 8601 or
relative text when available), and summary when available.

Fails if the query is empty, no source IDs are provided, a source is
unsupported, or a search page cannot be fetched or parsed.

<!-- NEWS_TOOLS_END -->

## Test with MCP Inspector

From the project root, run:

```bash
uv run fastmcp dev inspector --module src.server
```

This starts the server for development and launches MCP Inspector. Use the
local Inspector UI to view the available tools and call them, for example
`list_sources` or `get_latest_news`. Stop the process with `Ctrl+C`.

`ScraperNewsAdapter` defines the abstract interface for source-specific
web scrapers: search and article extraction. Latest-news retrieval is handled
separately by `RssNewsAdapter`.
