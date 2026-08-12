from fastapi import APIRouter, HTTPException

from webscraper.scrapers import get, register_router
from webscraper.shared.schemas import SearchRequest, SearchResponse

router = APIRouter(prefix="/sri", tags=["sri"])
register_router(router)


@router.post("/search", response_model=SearchResponse)
async def search_sri(req: SearchRequest):
    scraper = get("sri")
    if not scraper:
        raise HTTPException(status_code=404, detail="Scraper SRI no disponible")

    ok = await scraper.validate()
    if not ok:
        raise HTTPException(status_code=400, detail="Credenciales SRI no configuradas")

    result = await scraper.search(req.params)
    if result is None:
        return SearchResponse(
            job_id="", status="error", scraper="sri",
            message="No se obtuvieron resultados",
        )

    return SearchResponse(
        job_id="",
        status="done",
        scraper="sri",
        message=f"{len(result.data)} comprobantes encontrados",
    )
