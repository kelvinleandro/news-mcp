import unittest
from email.message import Message
from io import BytesIO
from unittest.mock import patch

from src.tools.get_latest_news import get_latest_news


class FeedResponse(BytesIO):
    def __init__(self, content: bytes, charset: str) -> None:
        super().__init__(content)
        self.headers = Message()
        self.headers["Content-Type"] = f"application/xml; charset={charset}"


class GetLatestNewsTests(unittest.TestCase):
    @patch("src.adapters.rss_news_adapter.urlopen")
    def test_parses_g1_atom_subtitle(self, mock_urlopen) -> None:
        mock_urlopen.return_value = BytesIO(
            b"""<?xml version="1.0"?>
            <rss xmlns:atom="http://www.w3.org/2005/Atom">
              <channel>
                <item>
                  <title>G1 headline</title>
                  <atom:subtitle>G1 summary</atom:subtitle>
                  <link>https://g1.globo.com/news/1</link>
                  <pubDate>Tue, 15 Dec 2026 14:02:13 -0000</pubDate>
                </item>
              </channel>
            </rss>"""
        )

        result = get_latest_news("g1_ce")

        self.assertEqual(
            result,
            [
                {
                    "title": "G1 headline",
                    "url": "https://g1.globo.com/news/1",
                    "published_at": "2026-12-15T14:02:13+00:00",
                    "summary": "G1 summary",
                }
            ],
        )

    @patch("src.adapters.rss_news_adapter.urlopen")
    def test_cleans_cdata_and_parses_portuguese_date(self, mock_urlopen) -> None:
        mock_urlopen.return_value = FeedResponse(
            """<?xml version="1.0"?>
            <rss><channel><item>
              <title><![CDATA[ Países da UE dão aval à ampliação ]]></title>
              <link><![CDATA[ https://www.folha.uol.com.br/news/1.htm ]]></link>
              <pubDate>Ter, 15 Dez 2026 11:01:25 -0200</pubDate>
            </item></channel></rss>""".encode("iso-8859-1"),
            charset="ISO-8859-1",
        )

        result = get_latest_news("folha_spaulo")

        self.assertEqual(result[0]["title"], "Países da UE dão aval à ampliação")
        self.assertEqual(result[0]["url"], "https://www.folha.uol.com.br/news/1.htm")
        self.assertEqual(result[0]["published_at"], "2026-12-15T11:01:25-02:00")
        self.assertNotIn("summary", result[0])

    @patch("src.adapters.rss_news_adapter.urlopen")
    def test_parses_metropoles_feed_with_description(self, mock_urlopen) -> None:
        mock_urlopen.return_value = BytesIO(
            b"""<?xml version="1.0" encoding="UTF-8"?>
            <rss version="2.0"><channel><item>
              <title>Metropoles headline</title>
              <link>https://www.metropoles.com/brasil/noticia-1</link>
              <pubDate>Wed, 16 Dec 2026 21:27:36 +0000</pubDate>
              <description>Resumo da noticia do Metropoles</description>
            </item></channel></rss>"""
        )

        result = get_latest_news("metropoles")

        self.assertEqual(
            result,
            [
                {
                    "title": "Metropoles headline",
                    "url": "https://www.metropoles.com/brasil/noticia-1",
                    "published_at": "2026-12-16T21:27:36+00:00",
                    "summary": "Resumo da noticia do Metropoles",
                }
            ],
        )

    @patch("src.adapters.rss_news_adapter.urlopen")
    def test_parses_folha_date_without_weekday(self, mock_urlopen) -> None:
        mock_urlopen.return_value = BytesIO(
            b"""<rss><channel><item>
              <title>Folha headline</title>
              <link>https://www.folha.uol.com.br/news/1</link>
              <pubDate>15 Dec 2026 10:31:00 -0300</pubDate>
            </item></channel></rss>"""
        )

        result = get_latest_news("folha_spaulo")

        self.assertEqual(result[0]["published_at"], "2026-12-15T10:31:00-03:00")

    @patch("src.adapters.rss_news_adapter.urlopen")
    def test_parses_cnn_utc_date(self, mock_urlopen) -> None:
        mock_urlopen.return_value = BytesIO(
            b"""<rss><channel><item>
              <title>CNN headline</title>
              <link>https://www.cnnbrasil.com.br/news/1</link>
              <pubDate>Tue, 15 Dec 2026 13:57:15 +0000</pubDate>
            </item></channel></rss>"""
        )

        result = get_latest_news("cnn_brasil")

        self.assertEqual(result[0]["published_at"], "2026-12-15T13:57:15+00:00")

    @patch("src.adapters.rss_news_adapter.urlopen")
    def test_parses_valor_economico_atom_subtitle(self, mock_urlopen) -> None:
        mock_urlopen.return_value = BytesIO(
            b"""<?xml version="1.0" encoding="UTF-8"?>
            <rss xmlns:atom="http://www.w3.org/2005/Atom" version="2.0">
              <channel>
                <item>
                  <title>Valor headline</title>
                  <atom:subtitle>Valor summary</atom:subtitle>
                  <link>https://valor.globo.com/news/1</link>
                  <pubDate>Tue, 15 Dec 2026 14:10:00 -0000</pubDate>
                </item>
              </channel>
            </rss>"""
        )

        result = get_latest_news("valor_economico")

        self.assertEqual(
            result,
            [
                {
                    "title": "Valor headline",
                    "url": "https://valor.globo.com/news/1",
                    "published_at": "2026-12-15T14:10:00+00:00",
                    "summary": "Valor summary",
                }
            ],
        )

    @patch("src.adapters.rss_news_adapter.urlopen")
    def test_parses_infomoney_feed(self, mock_urlopen) -> None:
        mock_urlopen.return_value = BytesIO(
            b"""<?xml version="1.0" encoding="UTF-8"?>
            <rss version="2.0">
              <channel>
                <item>
                  <title>InfoMoney headline</title>
                  <link>https://www.infomoney.com.br/news/1/</link>
                  <pubDate>Tue, 15 Dec 2026 20:31:44 +0000</pubDate>
                </item>
              </channel>
            </rss>"""
        )

        result = get_latest_news("infomoney")

        self.assertEqual(
            result,
            [
                {
                    "title": "InfoMoney headline",
                    "url": "https://www.infomoney.com.br/news/1/",
                    "published_at": "2026-12-15T20:31:44+00:00",
                }
            ],
        )

    @patch("src.adapters.rss_news_adapter.urlopen")
    def test_parses_news_sitemap_format(self, mock_urlopen) -> None:
        mock_urlopen.return_value = BytesIO(
            """<?xml version="1.0"?>
            <urlset xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">
              <url>
                <loc>https://diariodonordeste.verdesmares.com.br/news/1</loc>
                <news:news>
                  <news:title><![CDATA[ Notícia do Ceará ]]></news:title>
                  <news:publication_date>2026-12-15T11:01:11-03:00</news:publication_date>
                </news:news>
              </url>
            </urlset>""".encode()
        )

        result = get_latest_news("diario_do_nordeste")

        self.assertEqual(result[0]["title"], "Notícia do Ceará")
        self.assertEqual(
            result[0]["url"],
            "https://diariodonordeste.verdesmares.com.br/news/1",
        )
        self.assertEqual(result[0]["published_at"], "2026-12-15T11:01:11-03:00")

    @patch("src.adapters.rss_news_adapter.urlopen")
    def test_returns_no_more_than_twenty_items_sorted_newest_first(
        self, mock_urlopen
    ) -> None:
        entries = "".join(
            f"""<item>
              <title>Headline {index}</title>
              <link>https://g1.globo.com/news/{index}</link>
              <pubDate>Tue, 15 Dec 2026 14:{index:02}:00 +0000</pubDate>
            </item>"""
            for index in range(25)
        )
        mock_urlopen.return_value = BytesIO(
            f"<rss><channel>{entries}</channel></rss>".encode()
        )

        result = get_latest_news("g1")

        self.assertEqual(len(result), 20)
        self.assertEqual(result[0]["title"], "Headline 24")
        self.assertEqual(result[-1]["title"], "Headline 5")

    def test_rejects_unknown_source(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown source ID"):
            get_latest_news("unknown")
