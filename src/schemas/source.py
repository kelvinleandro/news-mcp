from typing import Literal, TypeAlias

from pydantic import BaseModel, HttpUrl


SourceId: TypeAlias = Literal[
    "diario_do_nordeste",
    "g1_ce",
    "g1",
    "folha_spaulo",
    "metropoles",
    "cnn_brasil",
    "valor_economico",
    "infomoney",
]


class NewsSource(BaseModel):
    id: SourceId
    name: str
    url: HttpUrl
    rss_url: HttpUrl
    rss_format: Literal["rss", "news_sitemap"] = "rss"
