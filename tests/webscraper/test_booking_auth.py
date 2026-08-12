import pytest
from unittest.mock import AsyncMock, MagicMock

from webscraper.shared.auth.booking_auth import BookingAuth


@pytest.fixture
def auth():
    return BookingAuth()


@pytest.fixture
def mock_page():
    page = MagicMock()
    page.url = "https://www.booking.com"
    page.goto = AsyncMock()
    page.wait_for_load_state = AsyncMock()
    page.wait_for_selector = AsyncMock()
    page.query_selector = AsyncMock(return_value=None)
    page.locator.return_value = MagicMock(
        first=MagicMock(
            count=AsyncMock(return_value=1),
            is_visible=AsyncMock(return_value=True),
            fill=AsyncMock(),
            click=AsyncMock(),
        ),
        count=AsyncMock(return_value=1),
    )
    return page


class TestBookingAuth:
    @pytest.mark.asyncio
    async def test_is_authenticated_found(self, auth, mock_page):
        mock_page.query_selector = AsyncMock(return_value=MagicMock())
        assert await auth.is_authenticated(mock_page) is True

    @pytest.mark.asyncio
    async def test_is_authenticated_not_found(self, auth, mock_page):
        assert await auth.is_authenticated(mock_page) is False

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
    async def test_login_no_signin_button(self, auth, mock_page):
        import asyncio
        mock_page.locator.return_value.first.count = AsyncMock(return_value=0)
        original_sleep = asyncio.sleep
        try:
            asyncio.sleep = AsyncMock()
            result = await auth.login(mock_page, {"email": "a@b.com", "password": "pwd"})
        finally:
            asyncio.sleep = original_sleep
        assert result is False
