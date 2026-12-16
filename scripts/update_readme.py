from pathlib import Path
import sys
from asyncio import run as async_run

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.services.source_service import list_sources
from src.server import mcp

README_PATH = PROJECT_ROOT / "README.md"

START_MARKER = "<!-- NEWS_SOURCES_START -->"
END_MARKER = "<!-- NEWS_SOURCES_END -->"
TOOLS_START_MARKER = "<!-- NEWS_TOOLS_START -->"
TOOLS_END_MARKER = "<!-- NEWS_TOOLS_END -->"


def generate_sources_markdown() -> str:
    sources = list_sources()

    lines = [
        "## News sources",
        "",
        "| Name | Website |",
        "| --- | --- |",
    ]

    for source in sources:
        lines.append(f"| {source.name} | [{source.url}]({source.url}) |")

    return "\n".join(lines)


async def generate_tools_list() -> str:
    tools = await mcp.list_tools()

    lines = ["The server provides these tools:", ""]
    for tool in tools:
        lines.append(f"- `{tool.name}`: {tool.description}")

    return "\n".join(lines)


def replace_section(
    content: str, start_marker: str, end_marker: str, generated: str
) -> str:
    start = content.find(start_marker)
    end = content.find(end_marker)

    if start == -1 or end == -1 or start >= end:
        raise ValueError("README markers not found or invalid.")

    return (
        content[: start + len(start_marker)]
        + "\n\n"
        + generated
        + "\n\n"
        + content[end:]
    )


def update_readme() -> None:
    content = README_PATH.read_text(encoding="utf-8")
    content = replace_section(
        content,
        START_MARKER,
        END_MARKER,
        generate_sources_markdown(),
    )
    content = replace_section(
        content,
        TOOLS_START_MARKER,
        TOOLS_END_MARKER,
        async_run(generate_tools_list()),
    )
    README_PATH.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    update_readme()
