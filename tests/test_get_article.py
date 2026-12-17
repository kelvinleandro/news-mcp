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

    def test_rejects_invalid_url(self) -> None:
        with self.assertRaisesRegex(ValueError, "Invalid article URL"):
            get_article("not-a-url")

    def test_rejects_unsupported_domain(self) -> None:
        with self.assertRaisesRegex(ValueError, "not implemented for URL host"):
            get_article("https://example.com/news/1")


if __name__ == "__main__":
    unittest.main()
