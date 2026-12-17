import unittest
from email.message import Message
from io import BytesIO
from unittest.mock import patch

from src.tools.get_article import get_article


class HtmlResponse(BytesIO):
    def __init__(self, content: bytes) -> None:
        super().__init__(content)
        self.headers = Message()
        self.headers["Content-Type"] = "text/html; charset=utf-8"


class GetArticleTests(unittest.TestCase):
    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_extracts_cnn_brasil_article_as_markdown_ignoring_ads(
        self, mock_urlopen
    ) -> None:
        mock_urlopen.return_value = HtmlResponse(
            """<html>
              <header><nav>Menu CNN</nav></header>
              <main>
                <article>
                  <header>
                    <div><h1>Líderes europeus defendem acordo</h1></div>
                    <div><h2>Declaração conjunta reforça apoio diplomático.</h2></div>
                    <div>
                      <time>
                        <span>16/12/26 às 21:18</span>
                        <span>|</span>
                        <span>Atualizado 16/12/26 às 21:30</span>
                      </time>
                    </div>
                  </header>
                  <div data-single-content="true">
                    <p>Primeiro parágrafo com <strong>destaque</strong>.</p>
                    <div aria-label="Publicidade"><p>Anúncio indesejado</p></div>
                    <h2>Subtítulo interno</h2>
                    <p>Segundo parágrafo com <a href="https://example.com">link</a>.</p>
                    <script>console.log("ignore")</script>
                  </div>
                </article>
              </main>
            </html>""".encode()
        )

        result = get_article(
            "https://www.cnnbrasil.com.br/internacional/lideres-europeus/"
        )

        self.assertEqual(
            result,
            (
                "# Líderes europeus defendem acordo\n\n"
                "Declaração conjunta reforça apoio diplomático.\n\n"
                "16/12/26 às 21:18 | Atualizado 16/12/26 às 21:30\n\n"
                "Primeiro parágrafo com **destaque**.\n\n"
                "## Subtítulo interno\n\n"
                "Segundo parágrafo com [link](https://example.com)."
            ),
        )
        self.assertNotIn("Anúncio indesejado", result)
        self.assertNotIn("console.log", result)

    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_extracts_diario_do_nordeste_article_as_markdown(
        self, mock_urlopen
    ) -> None:
        mock_urlopen.return_value = HtmlResponse(
            """<html>
              <section articlepreview="">
                <div>
                  <div>
                    <div>
                      <div class="flex flex-col items-start gap-4">
                        <div class="flex flex-col justify-start items-start gap-4">
                          <h1 class="articleHeading">Diário do Nordeste conquista cinco troféus</h1>
                          <p class="articleLead">Jornalistas foram premiados em diversas áreas.</p>
                        </div>
                        <div class="flex flex-col gap-3">
                          <div>
                            <span>Escrito por</span>
                            <strong>Redação</strong>
                            <span>producaodiario@svm.com.br</span>
                          </div>
                          <div>
                            <span>17 de Dezembro de 2026 - 09:20</span>
                            <span>(Atualizado às 09:23)</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
                <div class="prose articleContent">
                  <style>.articleContent a { color: #000; }</style>
                  <p>Primeiro parágrafo da <strong>matéria</strong>.</p>
                  <h2>Detalhes da premiação</h2>
                  <p>Segundo parágrafo com <a href="https://example.com">link</a>.</p>
                </div>
              </section>
            </html>""".encode()
        )

        result = get_article(
            "https://diariodonordeste.verdesmares.com.br/ceara/premio-1.123"
        )

        self.assertEqual(
            result,
            (
                "# Diário do Nordeste conquista cinco troféus\n\n"
                "Jornalistas foram premiados em diversas áreas.\n\n"
                "Escrito por Redação producaodiario@svm.com.br\n\n"
                "17 de Dezembro de 2026 - 09:20 (Atualizado às 09:23)\n\n"
                "Primeiro parágrafo da **matéria**.\n\n"
                "## Detalhes da premiação\n\n"
                "Segundo parágrafo com [link](https://example.com)."
            ),
        )
        self.assertNotIn(".articleContent", result)

    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_extracts_folha_spaulo_article_as_markdown(self, mock_urlopen) -> None:
        mock_urlopen.return_value = HtmlResponse(
            """<html>
              <article>
                <div class="c-content-head">
                  <h1 class="c-content-head__title">Lula confirma ministro da Defesa</h1>
                  <h2 class="c-content-head__subtitle">Anúncio ocorreu nesta quinta-feira.</h2>
                </div>
                <div class="c-signature">
                  <strong class="c-signature__author"><a href="/a1">Caio Spechoto</a></strong>
                  <strong class="c-signature__author"><a href="/a2">Mariana Brasil</a></strong>
                </div>
                <time class="c-more-options__published-date">17.dez.2026 às 10h08</time>
                <div class="c-news__body">
                  <p>Primeiro parágrafo com <strong>destaque</strong>.</p>
                  <div class="c-advertising c-advertising--300x250 rs_skip"><p>Publicidade indesejada</p></div>
                  <div class="player_dynad_tv rs_skip"><p>Player</p></div>
                  <p>Segundo parágrafo com <a href="https://example.com">link</a>.</p>
                </div>
              </article>
            </html>""".encode()
        )

        result = get_article(
            "https://www1.folha.uol.com.br/poder/2026/12/lula-confirma.shtml"
        )

        self.assertEqual(
            result,
            (
                "# Lula confirma ministro da Defesa\n\n"
                "Anúncio ocorreu nesta quinta-feira.\n\n"
                "Caio Spechoto, Mariana Brasil\n\n"
                "17.dez.2026 às 10h08\n\n"
                "Primeiro parágrafo com **destaque**.\n\n"
                "Segundo parágrafo com [link](https://example.com)."
            ),
        )
        self.assertNotIn("Publicidade indesejada", result)
        self.assertNotIn("Player", result)

    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_extracts_g1_article_as_markdown(self, mock_urlopen) -> None:
        mock_urlopen.return_value = HtmlResponse(
            """<html>
              <div class="mc-article-header">
                <h1>Guerra de liminares no STF</h1>
                <h2>Ministro pede sessão extraordinária.</h2>
                <p class="content-publication-data__from">Por Márcio Falcão, TV Globo — Brasília</p>
                <p class="content-publication-data__updated">17/12/2026 16h51 Atualizado 17/12/2026</p>
              </div>
              <div class="mc-article-body">
                <div class="mc-column content-text">
                  <p>Primeiro parágrafo da <strong>matéria</strong>.</p>
                </div>
                <div class="content-ads"><p>Anúncio G1</p></div>
                <div class="mc-column content-text">
                  <h2>Entenda o caso</h2>
                  <p>Segundo parágrafo com <a href="https://example.com">link</a>.</p>
                </div>
                <script>console.log("ignore")</script>
              </div>
            </html>""".encode()
        )

        result = get_article(
            "https://g1.globo.com/politica/noticia/2026/12/17/liminares.ghtml"
        )

        self.assertEqual(
            result,
            (
                "# Guerra de liminares no STF\n\n"
                "Ministro pede sessão extraordinária.\n\n"
                "Por Márcio Falcão, TV Globo — Brasília\n\n"
                "17/12/2026 16h51 Atualizado 17/12/2026\n\n"
                "Primeiro parágrafo da **matéria**.\n\n"
                "## Entenda o caso\n\n"
                "Segundo parágrafo com [link](https://example.com)."
            ),
        )
        self.assertNotIn("Anúncio G1", result)
        self.assertNotIn("console.log", result)

    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_extracts_infomoney_article_as_markdown(self, mock_urlopen) -> None:
        mock_urlopen.return_value = HtmlResponse(
            """<html>
              <div data-ds-component="article-title">
                <div>
                  <h1>FII tem cotas bloqueadas por ordem judicial</h1>
                  <div>Operações do fundo foram suspensas após comunicação da CVM.</div>
                </div>
              </div>
              <div data-ds-component="author-small">
                <span>Vinicius Alves</span>
                <time>17/12/2026 13h29</time>
                <span>•</span>
                <time>Atualizado 5 horas atrás</time>
              </div>
              <article data-ds-component="article" class="im-article">
                <p>Primeiro parágrafo sobre o <strong>SEQR11</strong>.</p>
                <div data-ds-component="ad">Continua depois da publicidade</div>
                <div class="cta-middle">Se inscreva agora!</div>
                <p>Segundo parágrafo com <a href="https://example.com">link</a>.</p>
              </article>
            </html>""".encode()
        )

        result = get_article(
            "https://www.infomoney.com.br/onde-investir/fii-tem-cotas-bloqueadas/"
        )

        self.assertEqual(
            result,
            (
                "# FII tem cotas bloqueadas por ordem judicial\n\n"
                "Operações do fundo foram suspensas após comunicação da CVM.\n\n"
                "Vinicius Alves 17/12/2026 13h29 • Atualizado 5 horas atrás\n\n"
                "Primeiro parágrafo sobre o **SEQR11**.\n\n"
                "Segundo parágrafo com [link](https://example.com)."
            ),
        )
        self.assertNotIn("Continua depois da publicidade", result)
        self.assertNotIn("Se inscreva agora!", result)

    @patch("src.adapters.metropoles_adapter.sync_playwright")
    def test_extracts_metropoles_article_as_markdown(
        self, mock_sync_playwright
    ) -> None:
        html = """<html>
          <article>
            <header>
              <h1>Congresso derruba vetos e libera reajustes</h1>
              <h2>Derrubada teve apoio do governo e impacto estimado em R$ 2,2 bilhões.</h2>
              <div>
                <div>
                  <div><a href="https://www.metropoles.com/author/kevin-lima" rel="author">Kevin Lima</a></div>
                  <div>17/12/2026 19:25<!-- -->, <span>atualizado <!-- -->17/12/2026 19:45</span></div>
                </div>
              </div>
            </header>
            <section>
              <div class="conteudoNoticia_conteudoNoticia__7AnHz">
                <p>Primeiro parágrafo da <strong>notícia</strong>.</p>
                <div aria-label="Publicidade"><p>Anúncio</p></div>
                <h2>Entenda os detalhes</h2>
                <p>Segundo parágrafo com <a href="https://example.com">link</a>.</p>
                <script>console.log("ignore")</script>
              </div>
            </section>
          </article>
        </html>"""
        browser = (
            mock_sync_playwright.return_value.__enter__.return_value.chromium.launch.return_value
        )
        page = browser.new_page.return_value
        page.content.return_value = html

        result = get_article(
            "https://www.metropoles.com/brasil/congresso-derruba-vetos"
        )

        self.assertEqual(
            result,
            (
                "# Congresso derruba vetos e libera reajustes\n\n"
                "Derrubada teve apoio do governo e impacto estimado em R$ 2,2 bilhões.\n\n"
                "Kevin Lima\n\n"
                "17/12/2026 19:25, atualizado 17/12/2026 19:45\n\n"
                "Primeiro parágrafo da **notícia**.\n\n"
                "## Entenda os detalhes\n\n"
                "Segundo parágrafo com [link](https://example.com)."
            ),
        )
        self.assertNotIn("Anúncio", result)
        self.assertNotIn("console.log", result)

    @patch("src.adapters.scraper_news_adapter.urlopen")
    def test_extracts_valor_economico_article_as_markdown(
        self, mock_urlopen
    ) -> None:
        mock_urlopen.return_value = HtmlResponse(
            """<html>
              <div class="content-head">
                <h1 class="content-head__title">Bolsas de NY saltam com techs</h1>
                <h2 class="content-head__subtitle">Índices avançam em dia de liquidez baixa.</h2>
              </div>
              <p class="content-publication-data__from">Por Valor — São Paulo</p>
              <p class="content-publication-data__updated">17/12/2026 19h55 Atualizado 17/12/2026 19h58</p>
              <div class="mc-article-body">
                <div class="mc-column content-text">
                  <p>Primeiro parágrafo sobre os <strong>mercados</strong>.</p>
                </div>
                <div class="content-ads"><p>Anúncio Valor</p></div>
                <div class="mc-column content-text">
                  <p>Segundo parágrafo com <a href="https://example.com">link</a>.</p>
                </div>
              </div>
            </html>""".encode()
        )

        result = get_article(
            "https://valor.globo.com/financas/noticia/2026/12/17/bolsas-ny.ghtml"
        )

        self.assertEqual(
            result,
            (
                "# Bolsas de NY saltam com techs\n\n"
                "Índices avançam em dia de liquidez baixa.\n\n"
                "Por Valor — São Paulo\n\n"
                "17/12/2026 19h55 Atualizado 17/12/2026 19h58\n\n"
                "Primeiro parágrafo sobre os **mercados**.\n\n"
                "Segundo parágrafo com [link](https://example.com)."
            ),
        )
        self.assertNotIn("Anúncio Valor", result)

    def test_rejects_invalid_url(self) -> None:
        with self.assertRaisesRegex(ValueError, "Invalid article URL"):
            get_article("not-a-url")

    def test_rejects_unsupported_domain(self) -> None:
        with self.assertRaisesRegex(ValueError, "not implemented for URL host"):
            get_article("https://example.com/news/1")


if __name__ == "__main__":
    unittest.main()
