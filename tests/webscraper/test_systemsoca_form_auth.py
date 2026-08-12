import pytest
from unittest.mock import AsyncMock, MagicMock

from webscraper.shared.auth.form_auth import FormAuth


@pytest.fixture
def auth():
    return FormAuth(
        base_url="https://example.com",
        email_sel="input#email",
        password_sel="input#password",
        submit_sel="button[type=submit]",
        logged_indicator="a[href*='/dashboard']",
    )


@pytest.fixture
def mock_page():
    page = MagicMock()
    page.url = "https://example.com/login"
    page.goto = AsyncMock()
    page.wait_for_load_state = AsyncMock()
    page.query_selector = AsyncMock(return_value=None)
    return page


class TestFormAuth:
    def test_init(self, auth):
        assert auth.base_url == "https://example.com"
        assert auth.login_url == "https://example.com/login"
        assert auth.email_sel == "input#email"
        assert auth.password_sel == "input#password"
        assert auth.submit_sel == "button[type=submit]"
        assert auth.logged_indicator == "a[href*='/dashboard']"

    def test_init_custom_login_path(self):
        auth = FormAuth(base_url="https://example.com", login_path="/signin")
        assert auth.login_url == "https://example.com/signin"

    @pytest.mark.asyncio
    async def test_is_authenticated_not_found(self, auth, mock_page):
        assert await auth.is_authenticated(mock_page) is False

    @pytest.mark.asyncio
    async def test_is_authenticated_found(self, auth, mock_page):
        mock_page.query_selector = AsyncMock(return_value=MagicMock())
        assert await auth.is_authenticated(mock_page) is True

    @pytest.mark.asyncio
    async def test_login_empty_creds(self, auth, mock_page):
        assert await auth.login(mock_page, {}) is False
        assert await auth.login(mock_page, {"email": "", "password": ""}) is False

    @pytest.mark.asyncio
    async def test_login_no_email_field(self, auth, mock_page):
        mock_page.query_selector = AsyncMock(return_value=None)
        mock_page.query_selector.side_effect = lambda sel: None
        result = await auth.login(mock_page, {"email": "test@test.com", "password": "pass"})
        assert result is False

    @pytest.mark.asyncio
    async def test_login_success(self, auth, mock_page):
        email_el = MagicMock(fill=AsyncMock())
        pw_el = MagicMock(fill=AsyncMock())

        async def click_submit():
            mock_page.url = "https://example.com/dashboard"

        submit_el = MagicMock(click=AsyncMock(side_effect=click_submit))

        def query_side_effect(sel):
            if sel == auth.email_sel:
                return email_el
            if sel == auth.password_sel:
                return pw_el
            if sel == auth.submit_sel:
                return submit_el
            return MagicMock()

        mock_page.query_selector = AsyncMock(side_effect=query_side_effect)

        result = await auth.login(mock_page, {"email": "test@test.com", "password": "pass"})
        assert result is True
        email_el.fill.assert_called_once_with("test@test.com")
        pw_el.fill.assert_called_once_with("pass")
        submit_el.click.assert_called_once()
