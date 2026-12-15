# News MCP

An MCP server for searching news portals.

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

`get_latest_news` accepts one of these source IDs: `diario_do_nordeste`,
`g1_ce`, `g1`, `folha_spaulo`, `uol`, `cnn_brasil`, `valor_economico`, or
`infomoney`.

`ScraperNewsAdapter` defines the abstract interface for future source-specific
web scrapers: search and article extraction. Latest-news retrieval is handled
separately by `RssNewsAdapter`.
