import threading
import unittest
from email.message import Message
from io import BytesIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from src.adapters import (
    CnnBrasilAdapter,
    DiarioDoNordesteAdapter,
    FolhaSPauloAdapter,
    G1Adapter,
    InfoMoneyAdapter,
    MetropolesAdapter,
    ScraperNewsAdapter,
    ValorEconomicoAdapter,
)
from src.tools.search_news import search_news


class SearchResponse(BytesIO):
    def __init__(self, content: bytes) -> None:
        super().__init__(content)
        self.headers = Message()
        self.headers["Content-Type"] = "text/html; charset=utf-8"


class SearchNewsTests(unittest.TestCase):
    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_searches_and_extracts_articles(self, mock_urlopen) -> None:
        mock_urlopen.return_value = SearchResponse(b"""<html><main>
              <div class="flex flex-col gap-2">
                <div class="flex flex-col gap-1">
                  <a href="/pontopoder/noticia-1">
                    <h2>Isencao de IPVA aprovada</h2>
                  </a>
                  <a href="/pontopoder/noticia-1">Medida foi aprovada na Alece.</a>
                </div>
                <div class="flex items-center gap-2 flex-wrap">
                  <a href="/autores/perfil/marcos-moreira">
                    <p class="text-slate-800 font-bold">Marcos Moreira</p>
                  </a>
                  <p>15 de Dezembro de 2026</p>
                </div>
              </div>
              <div class="pagination">1 2 3</div>
            </main></html>""")

        result = search_news("isenção de IPVA & Ceará", ["diario_do_nordeste"])

        self.assertEqual(
            result,
            [
                {
                    "title": "Isencao de IPVA aprovada",
                    "url": (
                        "https://diariodonordeste.verdesmares.com.br/"
                        "pontopoder/noticia-1"
                    ),
                    "published_at": "2026-12-15T00:00:00-03:00",
                    "summary": "Medida foi aprovada na Alece.",
                }
            ],
        )
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(urlparse(request.full_url).path, "/busca")
        self.assertEqual(
            parse_qs(urlparse(request.full_url).query),
            {"q": ["isenção de IPVA & Ceará"]},
        )

    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_omits_summary_when_not_present(self, mock_urlopen) -> None:
        mock_urlopen.return_value = SearchResponse(
            """<main><div class="flex flex-col gap-2">
              <div><a href="/noticia-2"><h2>Outra notícia</h2></a></div>
              <div><p>1 de Janeiro de 2026</p></div>
            </div></main>""".encode()
        )

        result = search_news("notícia", ["diario_do_nordeste"])

        self.assertNotIn("summary", result[0])

    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_preserves_relative_publication_date(self, mock_urlopen) -> None:
        mock_urlopen.return_value = SearchResponse(
            """<main><div class="flex flex-col gap-2">
              <div><a href="/noticia-3"><h2>Notícia recente</h2></a></div>
              <div class="flex items-center gap-2 flex-wrap">
                <a href="/autores/perfil/marcos-moreira">
                  <p class="text-slate-800 font-bold">Marcos Moreira</p>
                </a>
                <p>Há 2 horas</p>
              </div>
            </div></main>""".encode()
        )

        result = search_news("notícia", ["diario_do_nordeste"])

        self.assertEqual(result[0]["published_at"], "Há 2 horas")

    def test_rejects_empty_query(self) -> None:
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            search_news("   ")

    def test_rejects_empty_source_list(self) -> None:
        with self.assertRaisesRegex(ValueError, "At least one source ID"):
            search_news("notícia", [])

    def test_rejects_sources_without_search_adapters(self) -> None:
        with self.assertRaisesRegex(ValueError, "not implemented for source"):
            search_news("notícia", ["unknown"])

    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_reports_results_without_publication_dates(self, mock_urlopen) -> None:
        mock_urlopen.return_value = SearchResponse(
            """<main><div class="flex flex-col gap-2">
              <a href="/noticia-2"><h2>Outra notícia</h2></a>
            </div></main>""".encode()
        )

        with self.assertRaisesRegex(
            RuntimeError, "Search result 'Outra notícia' has no publication date"
        ):
            search_news("notícia", ["diario_do_nordeste"])

    def test_adapter_implements_scraper_news_adapter(self) -> None:
        adapter = DiarioDoNordesteAdapter()
        self.assertIsInstance(adapter, ScraperNewsAdapter)
        self.assertEqual(
            adapter.get_article("https://diariodonordeste.verdesmares.com.br/noticia"),
            "",
        )

    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_searches_cnn_brasil_articles(self, mock_urlopen) -> None:
        mock_urlopen.return_value = SearchResponse("""<ul data-section="article_list">
              <li><figure><figcaption>
                <a href="https://www.cnnbrasil.com.br/internacional/">
                  <span>Internacional</span>
                </a>
                <div>
                  <h2><a href="https://www.cnnbrasil.com.br/noticia/lula-g20/">
                    Análise: Lula endurece a política externa mas fica isolado no G20
                  </a></h2>
                  <span><a><span>Américo Martins</span></a></span>
                </div>
                <time datetime="2026-12-16 11:02:27">16/12/2026 | 11:02</time>
              </figcaption></figure></li>
            </ul>""".encode())

        result = search_news("estados unidos", ["cnn_brasil"])

        self.assertEqual(
            result,
            [
                {
                    "title": (
                        "Análise: Lula endurece a política externa mas fica isolado no G20"
                    ),
                    "url": "https://www.cnnbrasil.com.br/noticia/lula-g20/",
                    "published_at": "2026-12-16T11:02:27-03:00",
                }
            ],
        )
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(
            parse_qs(urlparse(request.full_url).query),
            {"search": ["estados unidos"], "orderby": ["date"], "order": ["desc"]},
        )
        self.assertIsInstance(CnnBrasilAdapter(), ScraperNewsAdapter)

    @patch("src.adapters.globo_search_adapter.sync_playwright")
    def test_searches_g1_and_g1_ce_with_same_adapter(
        self, mock_sync_playwright
    ) -> None:
        html = """<ul class="results__list">
          <li><div class="widget--info__text-container">
            <div class="widget--info__header">G1 Ceará</div>
            <a href="https://measures.globo.com/v1/click?c=busca&amp;u=https%3A%2F%2Fg1.globo.com%2Fce%2Fceara%2Fnoticia%2F2026%2F12%2F15%2Fpolicial.ghtml">
              <div class="widget--info__title">
                Policial militar é promovido a subtenente
              </div>
              <p class="widget--info__description">
                Suspeito é preso em <em>Fortaleza</em>.
              </p>
              <div class="widget--info__meta"><span>há 20 horas</span></div>
            </a>
          </div></li>
          <li class="video-widget"><div class="video-widget--info__text-container">
            <div class="widget--info__header">G1</div>
            <a href="https://measures.globo.com/v1/click?c=busca&amp;u=https%3A%2F%2Fg1.globo.com%2Fpolitica%2Fnoticia%2F2026%2F12%2F15%2Fbrasilia.ghtml">
              <div class="widget--info__title">Notícia de Brasília</div>
              <div class="widget--info__meta"><span>há 1 dia</span></div>
            </a>
          </div></li>
        </ul>"""
        browser = (
            mock_sync_playwright.return_value.__enter__.return_value.chromium.launch.return_value
        )
        page = browser.new_page.return_value
        page.content.return_value = html

        g1_results = search_news("fortaleza ceará", ["g1"])
        g1_ce_results = search_news("fortaleza ceará", ["g1_ce"])

        self.assertEqual(len(g1_results), 1)
        self.assertEqual(
            g1_results[0],
            {
                "title": "Policial militar é promovido a subtenente",
                "url": (
                    "https://g1.globo.com/ce/ceara/noticia/2026/12/15/" "policial.ghtml"
                ),
                "published_at": "há 20 horas",
                "summary": "Suspeito é preso em Fortaleza.",
            },
        )
        self.assertEqual(len(g1_ce_results), 1)
        self.assertEqual(
            g1_ce_results[0]["url"],
            "https://g1.globo.com/ce/ceara/noticia/2026/12/15/policial.ghtml",
        )
        self.assertIsInstance(G1Adapter("g1"), ScraperNewsAdapter)
        self.assertEqual(page.goto.call_count, 2)
        for call in page.goto.call_args_list:
            self.assertEqual(
                parse_qs(urlparse(call.args[0]).query),
                {"q": ["fortaleza ceará"]},
            )
        page.locator.assert_called_with("ul.results__list")

    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_searches_folha_spaulo_articles(self, mock_urlopen) -> None:
        mock_urlopen.return_value = SearchResponse("""<ol data-list="" class="u-list-unstyled">
              <li id="view-view" class="c-headline c-headline--newslist">
                <div class="c-headline__wrapper">
                  <div class="c-headline__content">
                    <a href="https://c-level.folha.uol.com.br/ia/2026/12/ia-planejou-viagem.shtml">
                      <h2 class="c-headline__title">
                        IA planejou toda a minha viagem a Porto Rico. Veja como foi
                      </h2>
                      <p class="c-headline__standfirst">
                        Pesquisa com mil viajantes dos <b>Estados</b> <b>Unidos</b>, 74% preferem reservar por conta própria.
                      </p>
                      <div style="clear: both;">
                        <time class="c-headline__dateline" itemprop="datePublished" datetime="16.dez.2026 às 16h50">
                          16.dez.2026 às 16h50
                        </time>
                      </div>
                    </a>
                  </div>
                </div>
              </li>
            </ol>""".encode())

        result = search_news("estados unidos", ["folha_spaulo"])

        self.assertEqual(
            result,
            [
                {
                    "title": (
                        "IA planejou toda a minha viagem a Porto Rico. Veja como foi"
                    ),
                    "url": "https://c-level.folha.uol.com.br/ia/2026/12/ia-planejou-viagem.shtml",
                    "published_at": "2026-12-16T16:50:00-03:00",
                    "summary": (
                        "Pesquisa com mil viajantes dos Estados Unidos, "
                        "74% preferem reservar por conta própria."
                    ),
                }
            ],
        )
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(
            parse_qs(urlparse(request.full_url).query),
            {"q": ["estados unidos"], "site": ["todos"]},
        )
        self.assertIsInstance(FolhaSPauloAdapter(), ScraperNewsAdapter)
        self.assertEqual(
            FolhaSPauloAdapter().get_article(
                "https://www1.folha.uol.com.br/noticia.shtml"
            ),
            "",
        )

    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_searches_infomoney_articles(self, mock_urlopen) -> None:
        mock_urlopen.return_value = SearchResponse(
            """[
              {
                "title": {"rendered": "Minidólar (WDOF27) mantém viés de alta"},
                "link": "https://www.infomoney.com.br/mercados/minidolar-wdof27/",
                "date": "2026-12-16T07:11:00",
                "excerpt": {"rendered": "<p>Contrato negocia próximo das médias móveis.</p>"}
              }
            ]""".encode()
        )

        result = search_news("bitcoin dólar", ["infomoney"])

        self.assertEqual(
            result,
            [
                {
                    "title": "Minidólar (WDOF27) mantém viés de alta",
                    "url": "https://www.infomoney.com.br/mercados/minidolar-wdof27/",
                    "published_at": "2026-12-16T07:11:00-03:00",
                    "summary": "Contrato negocia próximo das médias móveis.",
                }
            ],
        )
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(urlparse(request.full_url).path, "/wp-json/wp/v2/posts")
        self.assertEqual(
            parse_qs(urlparse(request.full_url).query),
            {
                "per_page": ["25"],
                "orderby": ["modified"],
                "order": ["desc"],
                "search": ["bitcoin dólar"],
                "status": ["publish"],
                "context": ["view"],
            },
        )
        self.assertIsInstance(InfoMoneyAdapter(), ScraperNewsAdapter)
        self.assertEqual(
            InfoMoneyAdapter().get_article(
                "https://www.infomoney.com.br/mercados/minidolar-wdof27/"
            ),
            "",
        )

    @patch("src.adapters.globo_search_adapter.sync_playwright")
    def test_searches_valor_economico_articles(self, mock_sync_playwright) -> None:
        html = """<ul class="results__list">
          <li class="widget widget--card widget--info"><div class="widget--info__text-container">
            <a href="https://measures.globo.com/v1/click?c=busca&amp;u=https%3A%2F%2Fvalor.globo.com%2Ffinancas%2Fnoticia%2F2026%2F12%2F16%2Ffundo.ghtml">
              <div class="widget--info__title">
                Kinea inicia operação de fundo imobiliário
              </div>
              <p class="widget--info__description">
                Operação ocorre em <em>Porto Alegre</em>.
              </p>
              <div class="widget--info__meta"><span>há 2 horas</span></div>
            </a>
          </div></li>
        </ul>"""
        browser = (
            mock_sync_playwright.return_value.__enter__.return_value.chromium.launch.return_value
        )
        page = browser.new_page.return_value
        page.content.return_value = html

        result = search_news("Porto Alegre", ["valor_economico"])

        self.assertEqual(
            result,
            [
                {
                    "title": "Kinea inicia operação de fundo imobiliário",
                    "url": "https://valor.globo.com/financas/noticia/2026/12/16/fundo.ghtml",
                    "published_at": "há 2 horas",
                    "summary": "Operação ocorre em Porto Alegre.",
                }
            ],
        )
        self.assertIsInstance(ValorEconomicoAdapter(), ScraperNewsAdapter)
        called_url = page.goto.call_args.args[0]
        self.assertEqual(urlparse(called_url).netloc, "valor.globo.com")
        self.assertEqual(
            parse_qs(urlparse(called_url).query),
            {"q": ["Porto Alegre"], "species": ["noticias"]},
        )
        page.locator.assert_called_with("ul.results__list")

    @patch("src.adapters.metropoles_adapter.sync_playwright")
    def test_searches_metropoles_articles(self, mock_sync_playwright) -> None:
        html = """<div class="gsc-expansionArea">
          <div class="gsc-webResult gsc-result">
            <div class="gsc-thumbnail-inside">
              <div class="gs-title">
                <a class="gs-title" href="https://www.metropoles.com/author/deivid-souza" data-ctorig="https://www.metropoles.com/author/deivid-souza">Deivid Souza - Metrópoles</a>
              </div>
            </div>
            <div class="gs-snippet">Imagem colorida de maços de notas de <b>dólar</b> norte-<b>americano</b>.</div>
          </div>
          <div class="gsc-webResult gsc-result">
            <div class="gsc-thumbnail-inside">
              <div class="gs-title">
                <a class="gs-title" href="https://www.metropoles.com/brasil/dolar-nesta-terca" data-ctorig="https://www.metropoles.com/brasil/dolar-nesta-terca">Com ata do Copom, dólar fecha em estabilidade</a>
              </div>
            </div>
            <div class="gs-snippet">há 1 dia ... Notas de <b>dólar</b> norte-<b>americano</b> sobem com cautela externa.</div>
          </div>
          <div class="gsc-webResult gsc-result">
            <div class="gsc-thumbnail-inside">
              <div class="gs-title">
                <a class="gs-title" href="https://www.metropoles.com/brasil/juros-eua" data-ctorig="https://www.metropoles.com/brasil/juros-eua">Como a taxa de juros nos EUA pressiona o Brasil</a>
              </div>
            </div>
            <div class="gs-snippet">10 de dez. de 2026 ... Impacto no câmbio e no <b>dólar</b>.</div>
          </div>
        </div>"""
        browser = (
            mock_sync_playwright.return_value.__enter__.return_value.chromium.launch.return_value
        )
        page = browser.new_page.return_value
        page.content.return_value = html

        result = search_news("dólar americano", ["metropoles"])

        self.assertEqual(
            result,
            [
                {
                    "title": "Com ata do Copom, dólar fecha em estabilidade",
                    "url": "https://www.metropoles.com/brasil/dolar-nesta-terca",
                    "published_at": "há 1 dia",
                    "summary": "Notas de dólar norte-americano sobem com cautela externa.",
                },
                {
                    "title": "Como a taxa de juros nos EUA pressiona o Brasil",
                    "url": "https://www.metropoles.com/brasil/juros-eua",
                    "published_at": "2026-12-10T00:00:00-03:00",
                    "summary": "Impacto no câmbio e no dólar.",
                },
            ],
        )
        self.assertIsInstance(MetropolesAdapter(), ScraperNewsAdapter)
        called_url = page.goto.call_args.args[0]
        self.assertEqual(urlparse(called_url).path, "/search")
        self.assertEqual(
            parse_qs(urlparse(called_url).query),
            {"q": ["dólar americano"]},
        )

    def test_searches_multiple_sources_in_parallel(self) -> None:
        barrier = threading.Barrier(2, timeout=2)

        def make_fake_adapter(title: str, url: str):
            class FakeAdapter(ScraperNewsAdapter):
                def search(self, query: str):
                    barrier.wait()
                    from src.schemas.news import NewsArticle

                    return [
                        NewsArticle(
                            title=f"{title}: {query}",
                            url=url,
                            published_at="2026-12-16T12:00:00-03:00",
                        )
                    ]

                def get_article(self, url: str) -> str:
                    return ""

            return FakeAdapter

        fake_adapters = {
            "cnn_brasil": make_fake_adapter(
                "CNN", "https://www.cnnbrasil.com.br/noticia-1"
            ),
            "folha_spaulo": make_fake_adapter(
                "Folha", "https://www1.folha.uol.com.br/noticia-1"
            ),
        }
        with patch.dict(
            "src.services.search_news_service._SEARCH_ADAPTERS",
            fake_adapters,
            clear=True,
        ):
            results = search_news("economia", ["cnn_brasil", "folha_spaulo"])

        self.assertEqual(
            [item["title"] for item in results],
            ["CNN: economia", "Folha: economia"],
        )


if __name__ == "__main__":
    unittest.main()
