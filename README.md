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
| UOL | [https://www.uol.com.br/](https://www.uol.com.br/) |
| CNN Brasil | [https://www.cnnbrasil.com.br/](https://www.cnnbrasil.com.br/) |
| Valor Econômico | [https://valor.globo.com/](https://valor.globo.com/) |
| InfoMoney | [https://www.infomoney.com.br/](https://www.infomoney.com.br/) |

<!-- NEWS_SOURCES_END -->

## Run

```bash
uv run python -m src.server
```

The server provides these tools:

- `list_sources`: returns available news sources by ID and name.
- `get_latest_news(source_id)`: returns up to 20 feed items, with each item's
  title, URL, publication date in ISO 8601 format, and summary when available.

## Test with MCP Inspector

From the project root, run:

```bash
uv run fastmcp dev inspector --module src.server
```

This starts the server for development and launches MCP Inspector. Use the
local Inspector UI to view the available tools and call them, for example
`list_sources` or `get_latest_news`. Stop the process with `Ctrl+C`.

`ScraperNewsAdapter` defines the abstract interface for future source-specific
web scrapers: search and article extraction. Latest-news retrieval is handled
separately by `RssNewsAdapter`.
