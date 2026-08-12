from fastapi import APIRouter, HTTPException

from webscraper.scrapers import get, register_router
from webscraper.shared.schemas import SearchRequest, SearchResponse

router = APIRouter(prefix="/booking", tags=["booking"])
register_router(router)


@router.post("/search", response_model=SearchResponse)
async def search_booking(req: SearchRequest):
    scraper = get("booking")
    if not scraper:
        raise HTTPException(status_code=404, detail="Scraper Booking no disponible")

    result = await scraper.search(req.params)
    if result is None:
        return SearchResponse(
            job_id="", status="error", scraper="booking",
            message="Error en la búsqueda",
        )

    return SearchResponse(
        job_id="",
        status="done",
        scraper="booking",
        message=f"{len(result.data)} resultados",
    )
