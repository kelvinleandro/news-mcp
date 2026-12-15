from src.schemas.source import NewsSource


_SOURCES = (
    NewsSource(
        id="diario_do_nordeste",
        name="Diário do Nordeste",
        url="https://diariodonordeste.verdesmares.com.br/",
    ),
    NewsSource(
        id="g1_ce",
        name="G1 Ceará",
        url="https://g1.globo.com/ce/ceara/",
    ),
    NewsSource(
        id="g1",
        name="G1",
        url="https://g1.globo.com/",
    ),
    NewsSource(
        id="folha_spaulo",
        name="Folha de S.Paulo",
        url="https://www.folha.uol.com.br/",
    ),
    NewsSource(
        id="uol",
        name="UOL",
        url="https://www.uol.com.br/",
    ),
    NewsSource(
        id="cnn_brasil",
        name="CNN Brasil",
        url="https://www.cnnbrasil.com.br/",
    ),
)


def list_sources() -> list[NewsSource]:
    return list(_SOURCES)
