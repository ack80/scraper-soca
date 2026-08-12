from fastapi import APIRouter

from webscraper.scrapers import get_all_scrapers
from webscraper.shared.schemas import ScraperInfo

router = APIRouter(prefix="/scrapers")


@router.get("/", response_model=list[ScraperInfo])
async def list_scrapers():
    return [ScraperInfo(
        name=s.name,
        label=s.label,
        version=s.version,
        available=True,
    ) for s in get_all_scrapers()]
