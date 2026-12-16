from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.services.source_service import list_sources

README_PATH = PROJECT_ROOT / "README.md"

START_MARKER = "<!-- NEWS_SOURCES_START -->"
END_MARKER = "<!-- NEWS_SOURCES_END -->"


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


def update_readme() -> None:
    content = README_PATH.read_text(encoding="utf-8")

    start = content.find(START_MARKER)
    end = content.find(END_MARKER)

    if start == -1 or end == -1 or start >= end:
        raise ValueError("README markers not found or invalid.")

    generated = generate_sources_markdown()

    updated_content = (
        content[: start + len(START_MARKER)]
        + "\n\n"
        + generated
        + "\n\n"
        + content[end:]
    )

    README_PATH.write_text(updated_content, encoding="utf-8")


if __name__ == "__main__":
    update_readme()
