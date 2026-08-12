import pytest
from unittest.mock import AsyncMock, MagicMock

from webscraper.shared.auth.keycloak import KeycloakAuth


@pytest.fixture
def auth():
    return KeycloakAuth(
        login_url="https://srienlinea.sri.gob.ec/auth/",
        selector_ruc="#usuario",
        selector_password="#password",
        selector_submit="#ingresar",
    )


@pytest.fixture
def mock_page():
    page = MagicMock()
    page.url = "https://srienlinea.sri.gob.ec/auth/realms/"
    page.goto = AsyncMock()
    page.wait_for_load_state = AsyncMock()
    page.fill = AsyncMock()
    page.click = AsyncMock()
    page.evaluate = AsyncMock()
    return page


class TestKeycloakAuth:
    @pytest.mark.asyncio
    async def test_is_authenticated_true(self, auth, mock_page):
        mock_page.url = "https://srienlinea.sri.gob.ec/comprobantes/"
        assert await auth.is_authenticated(mock_page) is True

    @pytest.mark.asyncio
    async def test_is_authenticated_false(self, auth, mock_page):
        assert await auth.is_authenticated(mock_page) is False

    @pytest.mark.asyncio
    async def test_login_already_authenticated(self, auth, mock_page):
        mock_page.url = "https://srienlinea.sri.gob.ec/comprobantes/"
        result = await auth.login(mock_page, {"ruc": "123", "password": "pwd"})
        assert result is True

    @pytest.mark.asyncio
    async def test_login_success(self, auth, mock_page):
        original_click = mock_page.click

        async def _click(sel):
            await original_click(sel)
            mock_page.url = "https://srienlinea.sri.gob.ec/comprobantes/"

        mock_page.click = _click
        result = await auth.login(mock_page, {"ruc": "123", "password": "pwd"})
        assert result is True
        assert mock_page.fill.called

    @pytest.mark.asyncio
    async def test_login_failure(self, auth, mock_page):
        import asyncio
        mock_page.evaluate = AsyncMock(return_value="Invalid credentials")
        original_sleep = asyncio.sleep
        try:
            asyncio.sleep = AsyncMock()
            result = await auth.login(mock_page, {"ruc": "123", "password": "wrong"})
        finally:
            asyncio.sleep = original_sleep
        assert result is False
