from fastapi import APIRouter

from webscraper.scrapers.systemsoca.scraper import SystemsocaScraper

router = APIRouter(prefix="/api/v1/systemsoca", tags=["systemsoca"])


@router.post("/search")
async def search(tenant: str, estado: str = "", sede: str = "", limit: int = 0):
    scraper = SystemsocaScraper()
    result = await scraper.search({
        "tenant": tenant,
        "estado": estado,
        "sede": sede,
        "limit": limit,
    })
    if result is None:
        return {"error": "Sin resultados"}
    return {"source": result.source, "count": len(result.data), "data": result.data}


# Registrar router
from webscraper.scrapers import register_router  # noqa: E402

register_router(router)
