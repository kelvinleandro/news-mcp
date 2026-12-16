from datetime import datetime

from pydantic import BaseModel, HttpUrl


class NewsArticle(BaseModel):
    title: str
    url: HttpUrl
    published_at: datetime | str
    summary: str | None = None
