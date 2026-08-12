from fastapi import APIRouter

from webscraper.scrapers import register_router

router = APIRouter(prefix="/flights", tags=["flights"])
register_router(router)


@router.get("/search")
async def search_flights():
    return {"message": "Scraper de vuelos - en construcción"}
