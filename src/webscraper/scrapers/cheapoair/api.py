import os

from fastapi import APIRouter, HTTPException

from webscraper.scrapers import get, register_router
from webscraper.shared.schemas import SearchRequest, SearchResponse

router = APIRouter(prefix="/cheapoair", tags=["cheapoair"])
register_router(router)


@router.post("/search", response_model=SearchResponse)
async def search_cheapoair(req: SearchRequest):
    scraper = get("cheapoair")
    if not scraper:
        raise HTTPException(status_code=404, detail="Scraper CheapOair no disponible")

    ok = await scraper.validate()
    if not ok:
        raise HTTPException(status_code=400, detail="Ejecutá --init primero para autenticar")

    result = await scraper.search(req.params)
    if result is None:
        return SearchResponse(
            job_id="", status="error", scraper="cheapoair",
            message="Error en la búsqueda o sesión expirada",
        )

    return SearchResponse(
        job_id="",
        status="done",
        scraper="cheapoair",
        message=f"{len(result.data)} resultados",
    )


@router.get("/status")
async def status():
    scraper = get("cheapoair")
    if not scraper:
        return {"available": False}
    scraper._load_creds()
    ok = await scraper.validate()
    return {
        "available": True,
        "authenticated": ok,
        "has_profile": os.path.isdir(scraper.profile_dir),
        "has_credentials": bool(scraper.email and scraper.password),
    }
