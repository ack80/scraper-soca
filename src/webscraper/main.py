from contextlib import asynccontextmanager

from fastapi import FastAPI

from webscraper.api.management import router as management_router
from webscraper.scrapers import get_routers
from webscraper.shared.config import settings

db_adapter = None

def get_db():
    return db_adapter

@asynccontextmanager
async def lifespan(app: FastAPI):
    global db_adapter
    if settings.db_type == "supabase":
        from webscraper.adapters.database.supabase import SupabaseAdapter
        db_adapter = SupabaseAdapter(settings.supabase_url, settings.supabase_key)
    else:
        from webscraper.adapters.database.sqlite import SQLiteAdapter
        db_adapter = SQLiteAdapter(settings.db_url)
        await db_adapter.init()
    yield
    if db_adapter:
        await db_adapter.close()


app = FastAPI(
    title=settings.app_name,
    version="2.0.0",
    lifespan=lifespan,
)

app.include_router(management_router, tags=["management"])
for router in get_routers():
    app.include_router(router)
