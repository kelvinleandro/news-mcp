from pydantic import BaseModel, HttpUrl


class NewsSource(BaseModel):
    id: str
    name: str
    url: HttpUrl
