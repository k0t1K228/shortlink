from datetime import datetime

from pydantic import AnyHttpUrl, BaseModel


class LinkCreate(BaseModel):
    url: AnyHttpUrl


class LinkOut(BaseModel):
    code: str
    url: str
    short_url: str
    hits: int
    created_at: datetime
