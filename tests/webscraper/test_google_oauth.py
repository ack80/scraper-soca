import pytest
from unittest.mock import AsyncMock, MagicMock

from webscraper.shared.auth.google_oauth import GoogleOAuth


@pytest.fixture
def auth():
    return GoogleOAuth(
        base_url="https://www.cheapoair.com",
        login_url="https://www.cheapoair.com/myaccount/login",
        continue_google_sel='button:has-text("Google")',
        logged_indicator_sel='[data-testid="my-account"]',
    )


@pytest.fixture
def mock_page():
    page = MagicMock()
    page.url = "https://www.cheapoair.com"
    page.goto = AsyncMock()
    page.wait_for_load_state = AsyncMock()
    page.query_selector = AsyncMock(return_value=None)
    page.locator.return_value = MagicMock(
        first=MagicMock(
            count=AsyncMock(return_value=1),
            fill=AsyncMock(),
            click=AsyncMock(),
        ),
        count=AsyncMock(return_value=1),
    )
    return page


class TestGoogleOAuth:
    @pytest.mark.asyncio
    async def test_is_authenticated_found(self, auth, mock_page):
        mock_page.query_selector = AsyncMock(return_value=MagicMock())
        assert await auth.is_authenticated(mock_page) is True

    @pytest.mark.asyncio
    async def test_is_authenticated_not_found(self, auth, mock_page):
        assert await auth.is_authenticated(mock_page) is False

    @pytest.mark.asyncio
    async def test_is_authenticated_exception(self, auth, mock_page):
        mock_page.query_selector = AsyncMock(side_effect=Exception)
        assert await auth.is_authenticated(mock_page) is False

    @pytest.mark.asyncio
    async def test_login_already_authenticated(self, auth, mock_page):
        import asyncio
        mock_page.query_selector = AsyncMock(return_value=MagicMock())
        original_sleep = asyncio.sleep
        try:
            asyncio.sleep = AsyncMock()
            result = await auth.login(mock_page, {"email": "a@b.com", "password": "pwd"})
        finally:
            asyncio.sleep = original_sleep
        assert result is True

    @pytest.mark.asyncio
    async def test_login_no_creds(self, auth, mock_page):
        import asyncio
        original_sleep = asyncio.sleep
        try:
            asyncio.sleep = AsyncMock()
            result = await auth.login(mock_page, {"email": "", "password": ""})
        finally:
            asyncio.sleep = original_sleep
        assert result is False

    @pytest.mark.asyncio
    async def test_login_no_google_button(self, auth, mock_page):
        import asyncio
        mock_page.locator.return_value.first.count = AsyncMock(return_value=0)
        original_sleep = asyncio.sleep
        try:
            asyncio.sleep = AsyncMock()
            result = await auth.login(mock_page, {"email": "a@b.com", "password": "pwd"})
        finally:
            asyncio.sleep = original_sleep
        assert result is False
