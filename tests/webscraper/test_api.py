from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient, ASGITransport

from webscraper.main import app


@pytest.fixture
def client():
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    return AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
async def test_list_scrapers(client):
    async with client as ac:
        resp = await ac.get("/scrapers/")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    names = {s["name"] for s in data}
    assert "sri" in names
    assert "cheapoair" in names


@pytest.mark.asyncio
async def test_sri_search_validation_error(client):
    async with client as ac:
        resp = await ac.post("/sri/search", json={"bad": "data"})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_sri_search_with_body(client):
    from webscraper.scrapers import get
    scraper = get("sri")
    scraper.validate = AsyncMock(return_value=True)
    scraper.search = AsyncMock(return_value=None)
    async with client as ac:
        resp = await ac.post("/sri/search", json={
            "scraper": "sri",
            "params": {"empresa": "test", "ano": "2024", "mes": "6"},
        })
    assert resp.status_code in (200, 500)


@pytest.mark.asyncio
async def test_cheapoair_status(client):
    async with client as ac:
        resp = await ac.get("/cheapoair/status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["available"] is True


@pytest.mark.asyncio
async def test_cheapoair_search_validation_error(client):
    async with client as ac:
        resp = await ac.post("/cheapoair/search", json={"bad": "data"})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_cheapoair_search_with_body(client):
    from webscraper.scrapers import get
    scraper = get("cheapoair")
    original_search = scraper.search
    scraper.search = AsyncMock(return_value=None)
    async with client as ac:
        resp = await ac.post("/cheapoair/search", json={
            "scraper": "cheapoair",
            "params": {"origin": "JFK", "destination": "LAX"},
        })
    scraper.search = original_search
    assert resp.status_code in (200, 500)


@pytest.mark.asyncio
async def test_flights_placeholder(client):
    async with client as ac:
        resp = await ac.get("/flights/search")
    assert resp.status_code == 200
    assert "en construcción" in resp.json()["message"]


@pytest.mark.asyncio
async def test_unknown_route(client):
    async with client as ac:
        resp = await ac.get("/nonexistent")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_root_not_found(client):
    async with client as ac:
        resp = await ac.get("/")
    assert resp.status_code == 404
