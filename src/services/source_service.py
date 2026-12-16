from src.schemas.source import NewsSource


_SOURCES = (
    NewsSource(
        id="diario_do_nordeste",
        name="Diário do Nordeste",
        url="https://diariodonordeste.verdesmares.com.br/",
        rss_url="https://diariodonordeste.verdesmares.com.br/cmlink/feed-ultima-hora-7.4842206",
        rss_format="news_sitemap",
    ),
    NewsSource(
        id="g1_ce",
        name="G1 Ceará",
        url="https://g1.globo.com/ce/ceara/",
        rss_url="https://g1.globo.com/rss/g1/ce/ceara/",
    ),
    NewsSource(
        id="g1",
        name="G1",
        url="https://g1.globo.com/",
        rss_url="https://g1.globo.com/rss/g1/",
    ),
    NewsSource(
        id="folha_spaulo",
        name="Folha de S.Paulo",
        url="https://www.folha.uol.com.br/",
        rss_url="https://feeds.folha.uol.com.br/emcimadahora/rss091.xml",
    ),
    NewsSource(
        id="metropoles",
        name="Metrópoles",
        url="https://www.metropoles.com/",
        rss_url="https://www.metropoles.com/feed",
    ),
    NewsSource(
        id="cnn_brasil",
        name="CNN Brasil",
        url="https://www.cnnbrasil.com.br/",
        rss_url="https://admin.cnnbrasil.com.br/feed/",
    ),
    NewsSource(
        id="valor_economico",
        name="Valor Econômico",
        url="https://valor.globo.com/",
        rss_url="https://pox.globo.com/rss/valor",
    ),
    NewsSource(
        id="infomoney",
        name="InfoMoney",
        url="https://www.infomoney.com.br/",
        rss_url="https://www.infomoney.com.br/feed/",
    ),
)


def list_sources() -> list[NewsSource]:
    return list(_SOURCES)
