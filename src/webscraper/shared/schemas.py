from typing import Any

from pydantic import BaseModel


class SearchRequest(BaseModel):
    scraper: str
    params: dict[str, Any]


class SearchResponse(BaseModel):
    job_id: str
    status: str
    scraper: str
    message: str


class ScraperInfo(BaseModel):
    name: str
    label: str
    version: str
    available: bool
