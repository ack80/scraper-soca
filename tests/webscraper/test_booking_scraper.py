import pytest
from unittest.mock import AsyncMock, MagicMock

from webscraper.scrapers.booking.scraper import BookingScraper
from webscraper.shared.ports import ScraperResult


@pytest.mark.asyncio
async def test_init():
    s = BookingScraper()
    assert s.name == "booking"
    assert s.label == "Booking.com — Hoteles"
    assert s.version == "1.0.0"


@pytest.mark.asyncio
async def test_validate():
    s = BookingScraper()
    assert await s.validate() is True


@pytest.mark.asyncio
async def test_search_no_destination():
    s = BookingScraper()
    result = await s.search({})
    assert result is None


@pytest.mark.asyncio
async def test_search_empty_destination():
    s = BookingScraper()
    result = await s.search({"destination": ""})
    assert result is None
