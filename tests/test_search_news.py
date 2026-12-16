import unittest
from email.message import Message
from io import BytesIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from src.adapters.cnn_brasil_adapter import CnnBrasilAdapter
from src.adapters.diario_do_nordeste_adapter import DiarioDoNordesteAdapter
from src.adapters.g1_adapter import G1Adapter
from src.adapters.scraper_news_adapter import ScraperNewsAdapter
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
            search_news("notícia", ["uol"])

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

    @patch("src.adapters.g1_adapter.sync_playwright")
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


if __name__ == "__main__":
    unittest.main()
