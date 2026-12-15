from src.services.source_service import list_sources as get_sources


def list_sources() -> list[dict[str, str]]:
    return [{"id": source.id, "name": source.name} for source in get_sources()]
