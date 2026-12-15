from src.services.source_service import list_sources as get_sources


def list_sources() -> list[dict[str, str]]:
    """List the news sources available to this server.

    Returns:
        The supported sources, each with its stable ``id`` and display ``name``.
        Pass a returned ID to tools that require a source.
    """
    return [{"id": source.id, "name": source.name} for source in get_sources()]
