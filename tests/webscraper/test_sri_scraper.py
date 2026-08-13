import pytest
from unittest.mock import AsyncMock, MagicMock

from webscraper.scrapers.sri.scraper import SriScraper
from webscraper.shared.ports import ScraperResult


@pytest.fixture
def mock_page():
    page = MagicMock()
    page.url = "https://srienlinea.sri.gob.ec/auth/"
    page.goto = AsyncMock()
    page.wait_for_load_state = AsyncMock()
    page.query_selector = AsyncMock(return_value=MagicMock())
    page.locator.return_value = MagicMock(
        first=MagicMock(
            click=AsyncMock(),
            count=AsyncMock(return_value=1),
            fill=AsyncMock(),
        ),
        count=AsyncMock(return_value=1),
        fill=AsyncMock(),
        click=AsyncMock(),
    )
    page.fill = AsyncMock()
    page.click = AsyncMock()
    page.evaluate = AsyncMock()
    page.select_option = AsyncMock()
    page.content = AsyncMock(return_value="<html></html>")
    page.on = MagicMock()
    return page


@pytest.fixture
def mock_context(mock_page):
    ctx = MagicMock()
    ctx.pages = [mock_page]
    ctx.close = AsyncMock()
    return ctx


@pytest.fixture
def mock_browser(mock_page, mock_context):
    browser = MagicMock()
    browser.page = AsyncMock(return_value=mock_page)
    browser.context = AsyncMock(return_value=mock_context)
    browser.close = AsyncMock()
    return browser


@pytest.mark.asyncio
async def test_init():
    s = SriScraper()
    assert s.name == "sri"
    assert s._browser is None


@pytest.mark.asyncio
async def test_init_with_browser(mock_browser):
    s = SriScraper(browser=mock_browser)
    assert s._browser is mock_browser


@pytest.mark.asyncio
async def test_label_tipo():
    s = SriScraper()
    assert "Factura" in s._label_tipo("1")


@pytest.mark.asyncio
async def test_label_tipo_unknown():
    s = SriScraper()
    assert s._label_tipo("99") == "Tipo-99"


@pytest.mark.asyncio
async def test_carpeta_tipo():
    s = SriScraper()
    assert "Factura" in s._carpeta_tipo("1")


@pytest.mark.asyncio
async def test_carpeta_tipo_unknown():
    s = SriScraper()
    assert s._carpeta_tipo("99") == "Tipo99"


def _row_html(ri: int, clave: str) -> str:
    return f"""
    <tr data-ri="{ri}">
      <td role="gridcell"><div class="ui-dt-c">{ri}</div></td>
      <td role="gridcell"><div class="ui-dt-c">1234567890001 | EMPRESA {ri}</div></td>
      <td role="gridcell"><div class="ui-dt-c">01-001-123456789</div></td>
      <td role="gridcell"><div class="ui-dt-c">{clave}</div></td>
      <td role="gridcell"><div class="ui-dt-c">2024-01-15</div></td>
      <td role="gridcell"><div class="ui-dt-c">2024-01-10</div></td>
      <td role="gridcell"><div class="ui-dt-c">100.00</div></td>
      <td role="gridcell"><div class="ui-dt-c">12.00</div></td>
      <td role="gridcell"><div class="ui-dt-c">112.00</div></td>
      <td role="gridcell"><div class="ui-dt-c">extra1</div></td>
      <td role="gridcell"><div class="ui-dt-c">extra2</div></td>
    </tr>
    """


@pytest.mark.asyncio
async def test_consolidar_filas_multiples_paginas():
    s = SriScraper()
    page1 = "tablaCompRecibidos rich-datatable " + "".join(
        _row_html(i, f"111111111111111111111111111111111111111111{i:04d}") for i in range(50)
    )
    page2 = "tablaCompRecibidos rich-datatable " + "".join(
        _row_html(i, f"222222222222222222222222222222222222222222{i:04d}") for i in range(31)
    )
    filas = s._consolidar_filas([page1, page2])
    assert len(filas) == 81
    assert filas[0]["nro"] == 1
    assert filas[-1]["nro"] == 81
    assert filas[50]["nro"] == 51


@pytest.mark.asyncio
async def test_extraer_filas():
    s = SriScraper()
    html = """
    <tr data-ri="0">
      <td role="gridcell"><div class="ui-dt-c">0</div></td>
      <td role="gridcell"><div class="ui-dt-c">1234567890001 | EMPRESA TEST</div></td>
      <td role="gridcell"><div class="ui-dt-c">01-001-123456789</div></td>
      <td role="gridcell"><div class="ui-dt-c">1234567890123456789012345678901234567890123</div></td>
      <td role="gridcell"><div class="ui-dt-c">2024-01-15</div></td>
      <td role="gridcell"><div class="ui-dt-c">2024-01-10</div></td>
      <td role="gridcell"><div class="ui-dt-c">100.00</div></td>
      <td role="gridcell"><div class="ui-dt-c">12.00</div></td>
      <td role="gridcell"><div class="ui-dt-c">112.00</div></td>
      <td role="gridcell"><div class="ui-dt-c">extra1</div></td>
      <td role="gridcell"><div class="ui-dt-c">extra2</div></td>
    </tr>
    """
    filas = s._extraer_filas(html)
    assert len(filas) == 1
    assert filas[0]["emisor_ruc"] == "1234567890001"
    assert filas[0]["total"] == "112.00"


@pytest.mark.asyncio
async def test_extraer_filas_celdas_insuficientes():
    s = SriScraper()
    html = '<tr data-ri="0"><td role="gridcell"><div class="ui-dt-c">x</div></td></tr>'
    filas = s._extraer_filas(html)
    assert len(filas) == 0


@pytest.mark.asyncio
async def test_login_already_authenticated(mock_page):
    mock_page.url = "https://srienlinea.sri.gob.ec/comprobantes/"
    s = SriScraper()
    result = await s._login(mock_page)
    assert result is True


@pytest.mark.asyncio
async def test_login_success(mock_page):
    s = SriScraper()
    s.ruc = "1234567890001"
    s.password = "testpass"
    mock_page.url = "https://srienlinea.sri.gob.ec/auth/realms/"
    original_click = mock_page.click

    async def _click(sel):
        await original_click(sel)
        mock_page.url = "https://srienlinea.sri.gob.ec/comprobantes/"

    mock_page.click = _click
    result = await s._login(mock_page)
    assert result is True
    assert mock_page.fill.called


@pytest.mark.asyncio
async def test_login_failure(mock_page):
    import asyncio
    mock_page.url = "https://srienlinea.sri.gob.ec/auth/realms/"
    mock_page.evaluate = AsyncMock(return_value="Invalid credentials")
    s = SriScraper()
    s.ruc = "1234567890001"
    s.password = "wrong"
    original_sleep = asyncio.sleep
    try:
        asyncio.sleep = AsyncMock()
        result = await s._login(mock_page)
    finally:
        asyncio.sleep = original_sleep
    assert result is False


@pytest.mark.asyncio
async def test_navegar_form_present(mock_page, mock_context):
    mock_page.query_selector = AsyncMock(return_value=MagicMock())
    s = SriScraper()
    result = await s._navegar(mock_page, mock_context)
    assert result is True
    assert s._page is mock_page


@pytest.mark.asyncio
async def test_navegar_form_absent(mock_page, mock_context):
    mock_page.query_selector = AsyncMock(return_value=None)
    s = SriScraper()
    result = await s._navegar(mock_page, mock_context)
    assert result is False


@pytest.mark.asyncio
async def test_search_with_browser(mock_browser, mock_page, mock_context):
    mock_page.url = "https://srienlinea.sri.gob.ec/comprobantes/"
    mock_page.query_selector = AsyncMock(return_value=MagicMock())
    s = SriScraper(browser=mock_browser)
    s.ruc = "1234567890001"
    s.password = "testpass"
    result = await s.search({"ano": "2024", "mes": "6"})
    assert result is None  # _consultar returns None when no ajax response


@pytest.mark.asyncio
async def test_download_without_page():
    s = SriScraper()
    result = await s.download([{"nro": "1", "_idx": 0}])
    assert result == []


@pytest.mark.asyncio
async def test_download_with_page(mock_page):
    s = SriScraper()
    s._page = mock_page
    mock_page.locator.return_value.count = AsyncMock(return_value=0)
    mock_page.eval_on_selector_all = AsyncMock(return_value=[])
    result = await s.download([{"nro": "1", "_idx": 0}])
    assert result == []


@pytest.mark.asyncio
async def test_download_skips_rows_not_on_current_page(mock_page):
    s = SriScraper()
    s._page = mock_page
    mock_page.locator.return_value.count = AsyncMock(return_value=0)
    mock_page.eval_on_selector_all = AsyncMock(return_value=[0, 1])
    result = await s.download([
        {"nro": "1", "_idx": 0},
        {"nro": "2", "_idx": 50},
    ])
    assert result == []


@pytest.mark.asyncio
async def test_export_creates_csv(tmp_path):
    s = SriScraper()
    s.schema.output_base = str(tmp_path)
    s.ruc = "1234567890001"
    s._params = {"empresa": "worldclass", "ano": "2026", "mes": "7", "tipo": "1"}
    items = [{"nro": "1", "emisor_ruc": "123", "total": "100"}]
    path = await s.export(items)
    assert path.endswith("resultados.csv")
    import os
    assert os.path.exists(path)


@pytest.mark.asyncio
async def test_export_without_params_returns_empty(tmp_path):
    s = SriScraper()
    s.schema.output_base = str(tmp_path)
    items = [{"nro": "1", "emisor_ruc": "123", "total": "100"}]
    assert await s.export(items) == ""
    import os
    assert list(os.walk(str(tmp_path)))[0][1] == []


@pytest.mark.asyncio
async def test_export_empty():
    s = SriScraper()
    assert await s.export([]) == ""
