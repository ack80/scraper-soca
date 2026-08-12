import pytest
from unittest.mock import AsyncMock, MagicMock, PropertyMock

from webscraper.scrapers.cheapoair.scraper import CheapOairScraper
from webscraper.shared.ports import ScraperResult


@pytest.fixture
def mock_page():
    page = MagicMock()
    page.url = "https://www.cheapoair.com"
    page.goto = AsyncMock()
    page.wait_for_load_state = AsyncMock()
    page.content = AsyncMock(return_value="<html></html>")
    page.title = AsyncMock(return_value="CheapOair")
    page.query_selector = AsyncMock(return_value=None)
    loc = MagicMock(
        first=MagicMock(
            count=AsyncMock(return_value=1),
            fill=AsyncMock(),
            click=AsyncMock(),
        ),
        count=AsyncMock(return_value=1),
        fill=AsyncMock(),
        click=AsyncMock(),
    )
    page.locator.return_value = loc
    return page


@pytest.fixture
def mock_logged_in_page():
    page = MagicMock()
    page.url = "https://www.cheapoair.com"
    page.goto = AsyncMock()
    page.wait_for_load_state = AsyncMock()
    page.content = AsyncMock(return_value="<html></html>")
    page.title = AsyncMock(return_value="CheapOair")
    page.query_selector = AsyncMock(return_value=MagicMock())
    loc = MagicMock(
        first=MagicMock(
            count=AsyncMock(return_value=1),
            fill=AsyncMock(),
            click=AsyncMock(),
        ),
        count=AsyncMock(return_value=0),
        fill=AsyncMock(),
        click=AsyncMock(),
    )
    page.locator.return_value = loc
    return page


@pytest.fixture
def mock_browser(mock_page):
    browser = MagicMock()
    browser.page = AsyncMock(return_value=mock_page)
    browser.context = AsyncMock(return_value=None)
    browser.close = AsyncMock()
    return browser


@pytest.mark.asyncio
async def test_init_no_browser():
    s = CheapOairScraper()
    assert s.name == "cheapoair"
    assert s._browser is None


@pytest.mark.asyncio
async def test_init_with_browser(mock_browser):
    s = CheapOairScraper(browser=mock_browser)
    assert s._browser is mock_browser


@pytest.mark.asyncio
async def test_is_logged_in_found(mock_page):
    mock_page.query_selector = AsyncMock(return_value=MagicMock())
    s = CheapOairScraper()
    assert await s._is_logged_in(mock_page) is True


@pytest.mark.asyncio
async def test_is_logged_in_not_found(mock_page):
    mock_page.query_selector = AsyncMock(return_value=None)
    s = CheapOairScraper()
    assert await s._is_logged_in(mock_page) is False


@pytest.mark.asyncio
async def test_is_logged_in_exception(mock_page):
    mock_page.query_selector = AsyncMock(side_effect=Exception)
    s = CheapOairScraper()
    assert await s._is_logged_in(mock_page) is False


@pytest.mark.asyncio
async def test_validate_no_profile():
    import webscraper.scrapers.cheapoair.scraper as mod
    s = CheapOairScraper()
    s._load_creds = MagicMock()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(mod, "settings", MagicMock(profile_dir="/nonexistent"))
        mp.setattr("os.path.isdir", lambda p: False)
        result = await s.validate()
        assert result is False


@pytest.mark.asyncio
async def test_validate_empty_profile():
    import webscraper.scrapers.cheapoair.scraper as mod
    s = CheapOairScraper()
    s._load_creds = MagicMock()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(mod, "settings", MagicMock(profile_dir="/tmp/fake"))
        mp.setattr("os.path.isdir", lambda p: True)
        mp.setattr("os.listdir", lambda p: [])
        result = await s.validate()
        assert result is False


@pytest.mark.asyncio
async def test_search_with_browser(mock_browser, mock_logged_in_page):
    s = CheapOairScraper(browser=mock_browser)
    mock_browser.page = AsyncMock(return_value=mock_logged_in_page)
    result = await s.search({"origin": "JFK", "destination": "LAX"})
    assert isinstance(result, ScraperResult)
    assert result.source == "cheapoair"
    assert mock_logged_in_page.goto.called


@pytest.mark.asyncio
async def test_search_logged_in(mock_browser, mock_logged_in_page):
    mock_browser.page = AsyncMock(return_value=mock_logged_in_page)
    s = CheapOairScraper(browser=mock_browser)
    result = await s.search({})
    assert result is not None
    assert result.source == "cheapoair"


@pytest.mark.asyncio
async def test_search_not_logged_in(mock_browser, mock_page):
    s = CheapOairScraper(browser=mock_browser)
    result = await s.search({})
    assert result is None
