import pytest
from unittest.mock import patch, MagicMock, AsyncMock


@pytest.mark.asyncio
async def test_app_title():
    from webscraper.main import app
    assert app.title == "webscraper"


@pytest.mark.asyncio
async def test_app_version():
    from webscraper.main import app
    assert app.version == "2.0.0"


@pytest.mark.asyncio
async def test_routers_loaded():
    from webscraper.scrapers import get_routers

    router_prefixes = {r.prefix for r in get_routers()}
    assert "/sri" in router_prefixes
    assert "/cheapoair" in router_prefixes
    assert "/flights" in router_prefixes


@pytest.mark.asyncio
async def test_lifespan_sqlite():
    from webscraper.main import lifespan, app
    from webscraper.shared.config import settings
    original = settings.db_type
    settings.db_type = "sqlite"
    with patch("webscraper.adapters.database.sqlite.SQLiteAdapter") as mock_adapter:
        instance = MagicMock()
        instance.init = AsyncMock()
        instance.close = AsyncMock()
        mock_adapter.return_value = instance
        async with lifespan(app):
            from webscraper.main import db_adapter
            assert db_adapter is instance
    settings.db_type = original


@pytest.mark.asyncio
async def test_lifespan_supabase():
    from webscraper.main import lifespan, app
    from webscraper.shared.config import settings
    original = settings.db_type
    settings.db_type = "supabase"
    with patch("webscraper.adapters.database.supabase.SupabaseAdapter") as mock_adapter:
        instance = MagicMock()
        instance.close = AsyncMock()
        mock_adapter.return_value = instance
        async with lifespan(app):
            from webscraper.main import db_adapter
            assert db_adapter is instance
    settings.db_type = original


@pytest.mark.asyncio
async def test_get_db():
    from webscraper.main import get_db, db_adapter
    assert get_db() is db_adapter
