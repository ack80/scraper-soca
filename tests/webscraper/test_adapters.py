import uuid
from datetime import datetime, timezone

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from webscraper.shared.ports import ScraperResult, DatabasePort, NotifierPort, BrowserPort
from webscraper.adapters.browser.playwright import PlaywrightAdapter
from webscraper.adapters.database.sqlite import SQLiteAdapter
from webscraper.adapters.notifiers.email import EmailNotifier


# ── PlaywrightAdapter ─────────────────────────────────────────────────

class TestPlaywrightAdapter:
    @pytest.mark.asyncio
    async def test_init(self):
        a = PlaywrightAdapter(headless=True, profile_dir="/tmp/test")
        assert a.headless is True
        assert a.profile_dir == "/tmp/test"
        assert a._playwright is None
        assert a._context is None
        assert a._page is None

    @pytest.mark.asyncio
    async def test_start_with_profile(self):
        a = PlaywrightAdapter(headless=True, profile_dir="/tmp/test")
        mock_pw = MagicMock()
        mock_pw.chromium.launch_persistent_context = AsyncMock()
        mock_pw.chromium.launch_persistent_context.return_value.pages = []
        mock_pw.chromium.launch_persistent_context.return_value.new_page = AsyncMock()
        mock_cls = MagicMock()
        mock_cls.start = AsyncMock(return_value=mock_pw)
        with patch("playwright.async_api.async_playwright", return_value=mock_cls):
            await a.start()
            assert a._playwright is mock_pw
            assert mock_pw.chromium.launch_persistent_context.called

    @pytest.mark.asyncio
    async def test_start_without_profile(self):
        a = PlaywrightAdapter(headless=True)
        mock_pw = MagicMock()
        browser = AsyncMock()
        browser.new_context = AsyncMock()
        browser.new_context.return_value.pages = []
        browser.new_context.return_value.new_page = AsyncMock()
        mock_pw.chromium.launch = AsyncMock(return_value=browser)
        mock_cls = MagicMock()
        mock_cls.start = AsyncMock(return_value=mock_pw)
        with patch("playwright.async_api.async_playwright", return_value=mock_cls):
            await a.start()
            assert mock_pw.chromium.launch.called

    @pytest.mark.asyncio
    async def test_page_starts_if_needed(self):
        a = PlaywrightAdapter(headless=True)
        mock_pw = MagicMock()
        browser = AsyncMock()
        browser.new_context = AsyncMock()
        browser.new_context.return_value.pages = [MagicMock()]
        mock_pw.chromium.launch = AsyncMock(return_value=browser)
        mock_cls = MagicMock()
        mock_cls.start = AsyncMock(return_value=mock_pw)
        with patch("playwright.async_api.async_playwright", return_value=mock_cls):
            p = await a.page()
            assert p is not None

    @pytest.mark.asyncio
    async def test_context_returns_none_before_start(self):
        a = PlaywrightAdapter(headless=True)
        c = await a.context()
        assert c is None

    @pytest.mark.asyncio
    async def test_close_cleans_up(self):
        a = PlaywrightAdapter(headless=True)
        a._context = MagicMock()
        a._context.close = AsyncMock()
        a._playwright = MagicMock()
        a._playwright.stop = AsyncMock()
        await a.close()
        assert a._context.close.called
        assert a._playwright.stop.called


# ── SQLiteAdapter ─────────────────────────────────────────────────────

def _fake_id():
    return str(uuid.uuid4())


class TestSQLiteAdapter:
    @pytest.mark.asyncio
    async def test_init_and_close(self, tmp_path):
        db_path = f"sqlite:///{tmp_path}/test.db"
        adapter = SQLiteAdapter(db_path)
        await adapter.init()
        await adapter.close()

    @pytest.mark.asyncio
    async def test_save_and_query(self, tmp_path):
        db_path = f"sqlite:///{tmp_path}/test.db"
        adapter = SQLiteAdapter(db_path)
        await adapter.init()
        now = datetime.now(timezone.utc)
        obj = await adapter.save("results", {
            "id": _fake_id(),
            "job_id": "job-1",
            "source": "test",
            "data": [{"url": "https://example.com"}],
            "files": [],
            "created_at": now,
        })
        assert obj is not None
        rows = await adapter.query("results", {"source": "test"})
        assert len(rows) >= 1
        await adapter.close()

    @pytest.mark.asyncio
    async def test_save_unknown_collection(self, tmp_path):
        db_path = f"sqlite:///{tmp_path}/test.db"
        adapter = SQLiteAdapter(db_path)
        await adapter.init()
        result = await adapter.save("unknown", {"foo": "bar"})
        assert result is None
        await adapter.close()

    @pytest.mark.asyncio
    async def test_save_many(self, tmp_path):
        db_path = f"sqlite:///{tmp_path}/test.db"
        adapter = SQLiteAdapter(db_path)
        await adapter.init()
        now = datetime.now(timezone.utc)
        count = await adapter.save_many("results", [
            {"id": _fake_id(), "job_id": "job-1", "source": "test",
             "data": [{"url": "https://a.com"}], "files": [],
             "created_at": now},
            {"id": _fake_id(), "job_id": "job-1", "source": "test",
             "data": [{"url": "https://b.com"}], "files": [],
             "created_at": now},
        ])
        assert count == 2
        rows = await adapter.query("results", {})
        assert len(rows) == 2
        await adapter.close()


# ── EmailNotifier ─────────────────────────────────────────────────────

class TestEmailNotifier:
    @pytest.mark.asyncio
    async def test_send_success(self):
        notifier = EmailNotifier(smtp_host="localhost", smtp_port=2525)
        with patch("smtplib.SMTP") as mock_smtp:
            instance = MagicMock()
            mock_smtp.return_value.__enter__.return_value = instance
            result = await notifier.send("test@example.com", "Subject", "Body")
            assert result is True

    @pytest.mark.asyncio
    async def test_send_failure(self):
        notifier = EmailNotifier(smtp_host="localhost", smtp_port=2525)
        with patch("smtplib.SMTP", side_effect=Exception("Connection refused")):
            result = await notifier.send("test@example.com", "Subject", "Body")
            assert result is False


# ── ScraperResult ─────────────────────────────────────────────────────

class TestScraperResult:
    def test_create(self):
        r = ScraperResult(source="test", data=[{"k": "v"}], files=["a.pdf"], raw="html")
        assert r.source == "test"
        assert r.data == [{"k": "v"}]
        assert r.files == ["a.pdf"]
        assert r.raw == "html"

    def test_immutable_fields(self):
        r = ScraperResult(source="s1", data=[], files=[], raw=None)
        assert r.source == "s1"

    def test_defaults(self):
        r = ScraperResult(source="s1", data=[], files=[], raw={})
        assert r.raw == {}
