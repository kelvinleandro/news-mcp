from src.adapters.globo_search_adapter import GloboSearchAdapter

SEARCH_URL = "https://valor.globo.com/busca/"


class ValorEconomicoAdapter(GloboSearchAdapter):
    search_url = SEARCH_URL
    source_name = "Valor Econômico"
    extra_query_params = {"species": "noticias"}
