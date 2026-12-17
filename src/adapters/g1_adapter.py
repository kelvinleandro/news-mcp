from typing import Literal

from src.adapters.globo_search_adapter import GloboSearchAdapter

SEARCH_URL = "https://g1.globo.com/busca/"
G1SourceId = Literal["g1", "g1_ce"]
_CEARA_PATH_PREFIX = "/ce/ceara/"


class G1Adapter(GloboSearchAdapter):
    search_url = SEARCH_URL
    source_name = "G1"

    def __init__(self, source_id: G1SourceId) -> None:
        self.source_id = source_id
        self.allowed_path_prefix = (
            _CEARA_PATH_PREFIX if source_id == "g1_ce" else None
        )
