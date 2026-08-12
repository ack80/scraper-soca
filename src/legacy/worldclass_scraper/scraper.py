"""Orquestador principal del scraper.

Responsabilidades (y solo estas):
  - Coordinar el ciclo: login → filtros → recolección → extracción → exportación.
  - Gestionar el ciclo de vida del navegador.
  - Controlar el pool de tareas concurrentes y el timeout por contrato.
  - Reportar progreso y resumen final en stdout.

Todo lo demás vive en módulos especializados.
"""
from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from worldclass_scraper.config import (
    CONCURRENCY,
    DEBUG,
    EMAIL,
    EXCEL_COMBINADO,
    EXCEL_COMBINADO_FILENAME,
    EXPORT_CSV,
    EXPORT_XLSX,
    HEADLESS,
    LOG_DIR,
    OUTPUT_DIR,
    MAX_RETRIES,
    MODO,
    PAGE_ACTION_TIMEOUT,
    PAGE_NAVIGATION_TIMEOUT,
    PAGE_READY_STATE_TIMEOUT,
    PARTIAL_EXPORT,
    PARTIAL_FORMAT,
    RETRY_BASE_DELAY,
    RETRY_JITTER,
    RETRY_MAX_DELAY,
    SAVE_EVERY,
    SELECTORS,
    SITIOS,
    TIMING_FACTOR,
    URLS,
    PASSWORD,
    AUTO_REDUCE_ON_ERRORS,
    ERROR_THRESHOLD,
    MIN_CONCURRENCY,
    CONCURRENCY_REDUCTION_STEP,
    AUTO_RECOVERY,
    STABLE_THRESHOLD,
    RECOVERY_STEP,
    MAX_CONCURRENCY,
)
from worldclass_scraper.modules.browser import AsyncBrowserManager
from worldclass_scraper.modules.auth import AsyncAuthManager
from worldclass_scraper.modules.concurrency import AdaptiveConcurrencyController
from worldclass_scraper.modules.extractors import ContractExtractor
from worldclass_scraper.modules.exporters import ExcelExporter, ExportOrchestrator
from worldclass_scraper.modules.filters import FilterManager
from worldclass_scraper.modules.logging import ScraperLogger
from worldclass_scraper.modules.progress import ProgressRenderer, TimeEstimator
from worldclass_scraper.modules.retry import RetryPolicy, retry_async
from worldclass_scraper.modules.utils import (
    RESET, BOLD, GREEN, YELLOW, CYAN, MAGENTA, RED,
    SYM_OK, SYM_ERR, SYM_WARN, SYM_ARROW, SYM_RESUME,
    SYM_FLAG, SYM_CHART, SYM_NEW, SYM_WAIT,
)

class AsyncWorldClassScraper:

    def __init__(
        self,
        base_url: str,
        email: str,
        password: str,
        headless: bool = True,
        timing_factor: float = 1.0,
        log_dir: str = LOG_DIR,
        output_dir: str = OUTPUT_DIR,
        max_retries: int = MAX_RETRIES,
        save_every: int = SAVE_EVERY,
        concurrency: int = CONCURRENCY,
    ) -> None:
        self.base_url = base_url
        self.email = email
        self.password = password
        self.headless = headless
        self.timing_factor = max(0.0, float(timing_factor))
        self._base_log_dir = log_dir
        self._base_output_dir = output_dir
        self.log_dir = log_dir
        self.output_dir = output_dir
        self.max_retries = max(1, max_retries)
        self.save_every = max(0, save_every)
        self.current_site = ''

        # ── módulos especializados ────────────────────────────────────────
        self.browser_manager = AsyncBrowserManager(
            headless=self.headless,
            navigation_timeout=PAGE_NAVIGATION_TIMEOUT,
            action_timeout=PAGE_ACTION_TIMEOUT,
        )
        self.logger = ScraperLogger(self.log_dir)
        self.extractor: Optional[ContractExtractor] = None  # se asigna por sitio en el loop
        self.exporter = ExcelExporter(self.output_dir)
        self.export_orchestrator = ExportOrchestrator(
            exporter=self.exporter,
            output_dir=self.output_dir,
            logger=self.logger,
            partial_export=PARTIAL_EXPORT,
            partial_format=PARTIAL_FORMAT,
            save_every=save_every,
        )
        self.concurrency_ctrl = AdaptiveConcurrencyController(
            initial=concurrency,
            min_concurrency=MIN_CONCURRENCY,
            max_concurrency=MAX_CONCURRENCY,
            error_threshold=ERROR_THRESHOLD,
            reduction_step=CONCURRENCY_REDUCTION_STEP,
            stable_threshold=STABLE_THRESHOLD,
            recovery_step=RECOVERY_STEP,
            auto_reduce=AUTO_REDUCE_ON_ERRORS,
            auto_recovery=AUTO_RECOVERY,
            logger=self.logger,
        )
        self.progress = ProgressRenderer()
        self.time_estimator: Optional[TimeEstimator] = None

        # ── estado mutable de ejecución ───────────────────────────────────
        self.main_page = None
        self.auth_manager: Optional[AsyncAuthManager] = None
        self.page_ready_state_timeout = PAGE_READY_STATE_TIMEOUT
        self.results: List[Dict[str, Any]] = []
        self.partial_checkpoint = 0
        self.save_lock = asyncio.Lock()
        self.stats = {'extracted': 0, 'errors': 0, 'skips': 0, 'processed': 0}
        self._last_panel_pct = 0

    COMPACT_THRESHOLD = 50

    # ── propiedades de compatibilidad ────────────────────────────────────────

    @property
    def concurrency(self) -> int:
        return self.concurrency_ctrl.concurrency

    def set_schema(self, schema) -> None:
        """Configura el schema del sitio activo. Llamar antes de procesar cada sitio."""
        self.output_dir = os.path.join(self._base_output_dir, schema.output_subdir)
        self.log_dir = os.path.join(self._base_log_dir, schema.name)
        self.export_orchestrator.output_dir = self.output_dir
        if self.auth_manager:
            self.auth_manager.storage_path = os.path.join(self.output_dir, 'auth_session.json')
        from worldclass_scraper.modules.extractors import ContractExtractor
        self.extractor = ContractExtractor(schema, self.output_dir, debug=DEBUG)

    # ── ciclo de vida del navegador ───────────────────────────────────────────

    async def start(self) -> None:
        os.makedirs(self.log_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)
        await self.browser_manager.start()

        storage_path = os.path.join(self.output_dir, 'auth_session.json')
        self.auth_manager = AsyncAuthManager(self.browser_manager, storage_path=storage_path)

        loaded = False
        try:
            loaded = await self.auth_manager.load_session()
        except Exception as exc:
            self.logger.error(f'auth_load_error={exc}')

        self.main_page = await self.browser_manager.new_page()
        if loaded:
            self.logger.summary(f'session_loaded={storage_path}')

    async def stop(self) -> None:
        if self.main_page:
            try:
                await self.main_page.close()
            except Exception:
                pass
            self.main_page = None
        await self.browser_manager.close()

    async def _recreate_browser_context(self) -> None:
        for attr in ('main_page', None):
            try:
                if attr and getattr(self, attr, None):
                    await getattr(self, attr).close()
            except Exception:
                pass
        for ctx_attr in ('context', 'browser'):
            try:
                obj = getattr(self.browser_manager, ctx_attr, None)
                if obj:
                    await obj.close()
            except Exception:
                pass

        await self.browser_manager.start()
        self.main_page = await self.browser_manager.new_page()

        if self.auth_manager and self.auth_manager.storage_exists():
            try:
                await self.auth_manager.load_session()
                await self.main_page.close()
                self.main_page = await self.browser_manager.new_page()
            except Exception:
                pass

    # ── login ─────────────────────────────────────────────────────────────────

    async def login(self) -> bool:
        # usar selectores del schema si está disponible, si no fallback a SELECTORS global
        selectors = SELECTORS
        if self.extractor and hasattr(self.extractor, 'schema'):
            selectors = self.extractor.schema.selectors
        return await self.auth_manager.login(
            page=self.main_page,
            email=self.email,
            password=self.password,
            login_url=self.base_url,
            selectors=selectors,
            output_dir=self.output_dir,
        )

    # ── navegación con retry ──────────────────────────────────────────────────

    def _calculate_delay(self, seconds: float) -> float:
        return max(0.0, float(seconds) * self.timing_factor)

    async def _wait(self, seconds: float) -> None:
        delay = self._calculate_delay(seconds)
        if delay > 0:
            await asyncio.sleep(delay)

    def _is_transient_error(self, exc: Exception) -> bool:
        markers = [
            'TargetClosedError',
            'Target page, context or browser has been closed',
            'net::ERR_',
            'ERR_ABORTED',
            'Timeout',
            'Frame detached',
        ]
        return any(m in str(exc) for m in markers)

    async def _wait_for_page_ready(self, page: Any) -> None:
        try:
            await page.wait_for_load_state('networkidle', timeout=self.page_ready_state_timeout)
        except Exception:
            pass

    async def _goto(self, page: Any, url: str, reintentos: int = 3) -> None:
        policy = RetryPolicy(
            retries=reintentos,
            base_delay=RETRY_BASE_DELAY,
            max_delay=RETRY_MAX_DELAY,
            jitter=RETRY_JITTER,
            timing_factor=self.timing_factor,
        )

        async def navigate() -> None:
            await page.goto(url, timeout=PAGE_NAVIGATION_TIMEOUT, wait_until='domcontentloaded')
            await self._wait_for_page_ready(page)

        async def on_retry(exc: Exception, attempt: int) -> None:
            nonlocal page
            self.logger.error(f'retry_goto={attempt}/{reintentos} | url={url} | mensaje={exc}')
            try:
                await page.close()
            except Exception:
                pass
            try:
                page = await self.browser_manager.new_page()
            except Exception as e:
                self.logger.error(f'new_page_failed={e} | recreating browser context')
                await self._recreate_browser_context()
                page = await self.browser_manager.new_page()

        await retry_async(
            navigate,
            policy,
            retry_if=lambda exc, attempt: attempt < reintentos and self._is_transient_error(exc),
            on_retry=on_retry,
        )

    # ── extracción de un contrato ─────────────────────────────────────────────

    async def extract_contract_page(self, url: str, estado: str, sede: str = '') -> Optional[Dict[str, Any]]:
        page = await self.browser_manager.new_page()
        try:
            await self._goto(page, url)
            await self._wait(0.3)
            if DEBUG:
                debug_dir = os.path.join(self.output_dir, 'debug')
                os.makedirs(debug_dir, exist_ok=True)
                debug_path = os.path.join(debug_dir, f'debug_detalle_{url.split("/")[-1]}.html')
                if not os.path.exists(debug_path):
                    with open(debug_path, 'w', encoding='utf-8') as fd:
                        fd.write(await page.content())
            return await self.extractor.extract(page, url, estado, sede)
        finally:
            await page.close()

    def _log_retry(self, estado: str, url: str):
        """Devuelve una coroutine callable para el on_retry de retry_async."""
        async def _inner(exc: Exception, attempt: int) -> None:
            self.logger.error(
                f'retry_extract={attempt}/{self.max_retries} | sitio={self.current_site}'
                f' | estado={estado} | url={url} | mensaje={exc}'
            )
        return _inner

    async def _append_result(self, detail: Dict[str, Any], prefix: str) -> None:
        async with self.save_lock:
            self.results.append(detail)
            if self.save_every and len(self.results) - self.partial_checkpoint >= self.save_every:
                self.partial_checkpoint = len(self.results)
                await self.export_orchestrator.export_partial(self.results, prefix)

    # ── procesamiento de un contrato (con retry y timeout) ────────────────────

    async def _process_contract(
        self, url: str, estado: str, prefix: str, sede: str, index: int, total: int
    ) -> None:
        compact = total > self.COMPACT_THRESHOLD
        if not compact:
            print(f'  {CYAN}{SYM_ARROW} [{index}/{total}]{RESET}: {url}')

        async def extract_action() -> Optional[Dict[str, Any]]:
            return await self.extract_contract_page(url, estado, sede)

        try:
            detail = await retry_async(
                extract_action,
                RetryPolicy(retries=self.max_retries, base_delay=1.0, max_delay=30.0,
                            jitter=0.1, timing_factor=self.timing_factor),
                retry_if=lambda exc, attempt: attempt < self.max_retries,
                on_retry=self._log_retry(estado, url),
            )
            if detail:
                detail['sitio'] = self.current_site
                await self._append_result(detail, prefix)
                self.stats['extracted'] += 1
                self.concurrency_ctrl.on_success()
                if self.time_estimator:
                    self.time_estimator.tick()
                self._print_contract_result(url, estado, sede, True)
            else:
                self.stats['skips'] += 1
                self.logger.skip(f'sitio={self.current_site} | estado={estado} | url={url} | motivo=sin datos útiles')
                if self.time_estimator:
                    self.time_estimator.tick()
                self._print_contract_result(url, estado, sede, False, 'sin datos útiles')
        except Exception as exc:
            msg = str(exc)
            self.logger.error(f'extract_failed={self.current_site} | estado={estado} | url={url} | mensaje={msg}')
            self.concurrency_ctrl.on_error(msg)
            self.stats['errors'] += 1
            if self.time_estimator:
                self.time_estimator.tick()
            self._print_contract_result(url, estado, sede, False, msg)
        finally:
            self.stats['processed'] += 1

    async def _process_contract_with_timeout(
        self, url: str, estado: str, prefix: str, sede: str, index: int, total: int
    ) -> None:
        timeout_s = max(180.0, PAGE_NAVIGATION_TIMEOUT / 1000 * 4)
        task = asyncio.create_task(
            self._process_contract(url, estado, prefix, sede, index, total)
        )
        try:
            await asyncio.wait_for(task, timeout=timeout_s)
        except asyncio.TimeoutError:
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, Exception):
                pass
            msg = f'timeout_extract={int(timeout_s)}s'
            self.logger.error(f'{msg} | sitio={self.current_site} | estado={estado} | url={url}')
            self.concurrency_ctrl.on_error(msg)
            self.stats['errors'] += 1
            self.stats['processed'] += 1
            self._print_contract_result(url, estado, sede, False, msg)
        except Exception:
            if not task.done():
                task.cancel()
                try:
                    await task
                except (asyncio.CancelledError, Exception):
                    pass
            raise

    # ── procesamiento de un estado completo ───────────────────────────────────

    async def process_state(
        self,
        estado: str,
        filtros: Dict[str, Any],
        limit: int = 0,
        resume: bool = False,
        mode: str = 'worldclass',
    ) -> List[Dict[str, Any]]:
        from worldclass_scraper.modules.utils import slugify

        sede_str = filtros.get('sede', '') or ''
        sede_slug = slugify(sede_str) if sede_str else 'sin-sede'
        estado_slug = slugify(estado)

        # ── leer índice de progreso ───────────────────────────────────────
        start_page = 1
        known_numbers: set[str] = set()
        idx = {}
        if resume:
            idx = self.export_orchestrator.read_index(sede_slug, estado_slug, mode)
            if idx:
                saved_total  = idx.get('total_paginas', 0)
                saved_ultima = idx.get('ultima_pagina', 0)
                known_numbers = {c.upper() for c in idx.get('contratos', [])}
                is_migrated   = idx.get('migrated', False)

                if saved_total and saved_ultima >= saved_total:
                    print(f'  {SYM_OK} Resume: {estado} [{sede_slug}] ya está completo ({saved_ultima}/{saved_total} págs) — omitiendo')
                    return self.results

                elif saved_ultima > 0:
                    # índice generado por el scraper nuevo — saltar al punto exacto
                    start_page = saved_ultima + 1
                    print(f'  {SYM_RESUME} Resume: {estado} [{sede_slug}] — continuando desde página {start_page} ({len(known_numbers)} contratos ya extraídos)')

                elif is_migrated and known_numbers:
                    # índice migrado: no sabemos la página exacta con certeza.
                    # Recorremos la paginación completa pero filtramos los contratos
                    # ya conocidos — garantiza integridad sin riesgo de saltar contratos.
                    print(
                        f'  {SYM_RESUME} Resume (migrado): {estado} [{sede_slug}] — '
                        f'{len(known_numbers)} contratos conocidos, '
                        f'recorriendo paginación completa y filtrando'
                    )
                    # start_page = 1 (default — no estimamos)

        await self._goto(self.main_page, f"{self.base_url}{URLS['contratos']}")
        await self._wait(1)

        filter_manager = FilterManager(
            selectors=self.extractor.schema.selectors if self.extractor else SELECTORS,
            base_url=self.base_url,
        )
        await filter_manager.apply_filters(self.main_page, filtros, estado)

        # página 1 siempre (para detectar contratos nuevos), luego start_page
        new_from_p1: List[str] = []
        if resume and start_page > 1:
            urls_p1, _ = await filter_manager.collect_contract_urls(
                self.main_page, estado, self.output_dir, debug=DEBUG, start_page=1
            )
            # solo los que no están en el índice
            new_from_p1 = [
                u for u in urls_p1
                if u.rstrip('/').split('/')[-1].upper() not in known_numbers
            ]
            if new_from_p1:
                print(f'  {SYM_RESUME} {len(new_from_p1)} contrato(s) nuevo(s) detectado(s) en página 1')
            # recargar filtros para volver a la lista paginada desde start_page
            await self._goto(self.main_page, f"{self.base_url}{URLS['contratos']}")
            await self._wait(1)
            await filter_manager.apply_filters(self.main_page, filtros, estado)

        urls_pending, total_pages = await filter_manager.collect_contract_urls(
            self.main_page, estado, self.output_dir, debug=DEBUG, start_page=start_page
        )

        # combinar nuevos de página 1 con los pendientes
        urls = new_from_p1 + [u for u in urls_pending if u not in new_from_p1]

        # filtrar los que ya están en el índice (por si alguno aparece en páginas pendientes también)
        if known_numbers:
            before = len(urls)
            urls = [
                u for u in urls
                if u.rstrip('/').split('/')[-1].upper() not in known_numbers
            ]
            skipped = before - len(urls)
            if skipped:
                print(f'  {SYM_RESUME} {skipped} contrato(s) del índice omitidos')

        if limit and len(urls) > limit:
            print(f'  {SYM_WARN} Límite aplicado: {limit} de {len(urls)} contratos')
            urls = urls[:limit]

        if not urls:
            print(f'  ℹ No hay contratos nuevos para {estado}')
            return self.results

        total = len(urls)
        print(f'{SYM_ARROW} Extrayendo detalle de {total} contratos...')

        # ── panel de inicio con ETA ───────────────────────────────────────
        self.time_estimator = TimeEstimator(total=total)
        self.time_estimator.start()
        self._last_panel_pct = 0
        self.time_estimator.print_panel(estado=estado, sede=sede_str)

        prefix = f'{self.current_site}_{estado}'.replace(' ', '_')
        sede = filtros.get('sede', '')

        pending = list(enumerate(urls, start=1))
        while pending:
            batch_size = max(1, self.concurrency)
            batch, pending = pending[:batch_size], pending[batch_size:]

            results = await asyncio.gather(
                *[asyncio.create_task(
                    self._process_contract_with_timeout(url, estado, prefix, sede, idx_n, total)
                  ) for idx_n, url in batch],
                return_exceptions=True,
            )
            for r in results:
                if isinstance(r, Exception):
                    self.logger.error(
                        f'unhandled_contract_task_exception={r} | sitio={self.current_site} | estado={estado}'
                    )

            if self.concurrency_ctrl.error_streak >= self.concurrency_ctrl.error_threshold and pending:
                self.logger.error(f'batch_error_threshold_reached | sitio={self.current_site}')
                try:
                    await self._recreate_browser_context()
                except Exception as exc:
                    self.logger.error(f'recreate_on_batch_error_failed={exc}')
                await asyncio.sleep(self._calculate_delay(2.0))

        # ── actualizar índice con los contratos recién extraídos ──────────
        new_numbers = [
            r.get('Numero_Contrato', '').strip()
            for r in self.results
            if r.get('Numero_Contrato', '').strip()
        ]
        all_numbers = list({*[c for c in idx.get('contratos', [])], *new_numbers})
        ultima_pagina = (start_page - 1 + (total_pages - start_page + 1)) if start_page > 1 else total_pages
        self.export_orchestrator.write_index(
            sede_slug=sede_slug,
            estado_slug=estado_slug,
            mode=mode,
            ultima_pagina=total_pages,
            total_paginas=total_pages,
            contratos=all_numbers,
        )
        self.logger.summary(
            f'index_updated | sede={sede_slug} | estado={estado_slug}'
            f' | paginas={total_pages} | contratos={len(all_numbers)}'
        )

        self._last_panel_pct = 0
        self.progress.print_final(self.stats['processed'], total)
        if self.time_estimator:
            if total > self.COMPACT_THRESHOLD:
                self.time_estimator.print_panel(estado=estado, sede=sede_str)
            else:
                print(f'\n  {GREEN}{SYM_FLAG} Completado:{RESET} {self.time_estimator.done}/{total} contratos '
                      f'en {BOLD}{self.time_estimator.elapsed_str()}{RESET} '
                      f'· velocidad media: {self.time_estimator.speed_str()}')
        return self.results

    # ── exportación (delegada al orquestador) ────────────────────────────────

    async def export_site_reports(
        self,
        sitio: Dict[str, Any],
        mode: str = 'todos',
        sede_override: str = '',
        rows: Optional[List[Dict[str, Any]]] = None,
        export_csv: Optional[bool] = None,
        export_xlsx: Optional[bool] = None,
    ) -> None:
        await self.export_orchestrator.export_site_reports(
            sitio=sitio,
            rows=rows if rows is not None else self.results,
            mode=mode,
            sede_override=sede_override,
            export_csv=EXPORT_CSV if export_csv is None else export_csv,
            export_xlsx=EXPORT_XLSX if export_xlsx is None else export_xlsx,
        )

    # ── utilidades de presentación ────────────────────────────────────────────

    def print_dashboard(
        self, mode: str, contract_url: str, estado: str, sede: str,
        export_csv: bool, export_xlsx: bool,
        fecha_inicio: str = '', fecha_fin: str = '',
        timing_factor: float = 1.0, limit: int = 0,
    ) -> None:
        border = f"{CYAN}{'=' * 62}{RESET}"
        export_label = (
            'CSV + XLSX' if export_csv and export_xlsx
            else 'CSV' if export_csv
            else 'XLSX' if export_xlsx
            else '[ninguno]'
        )
        limit_label = f'{limit}' if limit else 'todos'
        timing_label = f'{timing_factor:.1f}x' if timing_factor != 1.0 else '1.0x (normal)'
        fechas = f'{fecha_inicio or "default"} {SYM_ARROW} {fecha_fin or "default"}'
        print(border)
        print(f'{BOLD}{MAGENTA}WORLD CLASS SCRAPER - DASHBOARD DE EJECUCIÓN{RESET}')
        print(f'{GREEN}  Modo          : {RESET}{mode}')
        print(f'{GREEN}  Sede          : {RESET}{sede or "[todas]"}{YELLOW}{" (sin filtrar)" if not sede else ""}{RESET}')
        print(f'{GREEN}  Estado        : {RESET}{estado or "[todos]"}')
        print(f'{GREEN}  Fechas        : {RESET}{fechas}')
        print(f'{GREEN}  Timing factor : {RESET}{timing_label}')
        print(f'{GREEN}  Límite        : {RESET}{limit_label}')
        print(f'{GREEN}  Export        : {RESET}{export_label}')
        print(f'{GREEN}  Output        : {RESET}{self.output_dir}')
        print(f'{GREEN}  Logs          : {RESET}{self.log_dir}')
        if contract_url:
            print(f'{GREEN}  Contract      : {RESET}{contract_url}')
        if not sede:
            print(f'  {YELLOW}{SYM_WARN} Sin sede específica — se procesarán todas las sedes del esquema{RESET}')
        print(border)

    def print_resume_progress(
        self,
        sitios_a_procesar: List[Dict[str, Any]],
        estado_filter: str,
        sede_filter: str,
        mode: str,
    ) -> None:
        """Imprime una tabla de progreso previo leyendo los índices JSON disponibles."""
        from worldclass_scraper.modules.utils import slugify

        divider = f"{CYAN}{'-' * 62}{RESET}"
        print(divider)
        print(f'{BOLD}{CYAN} PROGRESO PREVIO  (--resume){RESET}')
        print(f'{CYAN}  {"Estado":<16} {"Sede":<22} {"Extraídos":>10}  {"Páginas":<12}  {"Estado"}{RESET}')
        print(divider)

        total_extraidos = 0
        total_pendientes = 0
        has_any = False

        for sitio in sitios_a_procesar:
            filtros = sitio.get('filtros', {})
            sede_cfg = sede_filter or filtros.get('sede', '')
            sedes = [sede_cfg] if sede_cfg else sitio.get('sedes', [sede_cfg])
            estados = [estado_filter] if estado_filter else sitio.get('estados', [])

            for sede_name in sedes:
                sede_slug = slugify(sede_name) if sede_name else 'sin-sede'
                for est in estados:
                    estado_slug = slugify(est)
                    idx = self.export_orchestrator.read_index(sede_slug, estado_slug, mode)

                    if idx:
                        has_any = True
                        ultima   = idx.get('ultima_pagina', 0)
                        total_p  = idx.get('total_paginas', 0)
                        extraidos = idx.get('extraidos', 0)
                        total_extraidos += extraidos

                        if total_p and ultima >= total_p:
                            status = f'{GREEN}{SYM_OK} completo{RESET}'
                        else:
                            pendiente = (total_p - ultima) if total_p else '?'
                            total_pendientes += (total_p - ultima) if isinstance(pendiente, int) else 0
                            status = f'{YELLOW}{SYM_WAIT} págs {ultima+1}-{total_p or "?"} pendientes{RESET}'

                        paginas_str = f'{ultima}/{total_p}' if total_p else f'{ultima}/?'
                    else:
                        status = f'{CYAN}{SYM_NEW} sin extracciones{RESET}'
                        extraidos = 0
                        paginas_str = '—'

                    sede_label = (sede_name[:20] + '..') if len(sede_name) > 22 else sede_name
                    print(
                        f'  {est:<16} {sede_label:<22} {extraidos:>10}  {paginas_str:<12}  {status}'
                    )

        print(divider)
        if has_any:
            print(f'{GREEN}  Total extraídos   : {total_extraidos}{RESET}')
            if total_pendientes:
                print(f'{YELLOW}  Páginas pendientes: ~{total_pendientes} págs ({total_pendientes * 15} contratos aprox){RESET}')
        else:
            print(f'{CYAN}  Sin extracciones previas — se procesará todo desde cero{RESET}')
        print(f"{CYAN}{'=' * 62}{RESET}")

    def _print_contract_result(self, url: str, estado: str, sede: str, success: bool, error: str = '') -> None:
        total = self.time_estimator.total if self.time_estimator else 0
        compact = total > self.COMPACT_THRESHOLD

        if compact:
            if not success:
                contract_id = url.rstrip('/').split('/')[-1]
                print(f'  {RED}{SYM_ERR} {contract_id}{RESET} {SYM_ARROW} {error}')
            est = self.time_estimator
            if not (est and est.done > 0 and est.done % 50 == 0):
                return
            pct = min(100, int(est.done * 100 / est.total)) if est.total > 0 else 0
            milestones = [25, 50, 75]
            next_ms = next((m for m in milestones if m > self._last_panel_pct), None)
            if next_ms is not None and pct >= next_ms:
                self._last_panel_pct = next_ms
                est.print_panel()
            else:
                print(f'  {CYAN}{SYM_CHART} {est.done}/{est.total} ({pct}%) · {est.speed_str()} · {SYM_FLAG} {est.eta_full_str()}{RESET}')
            return

        label = f'{GREEN}{SYM_OK}{RESET}' if success else f'{RED}{SYM_ERR}{RESET}'
        location = f' [{sede}]' if sede else ''
        contract_id = url.rstrip('/').split('/')[-1]
        msg = f'  {label} {contract_id}{location}'
        if error:
            msg += f' {RED}{SYM_ARROW} {error}{RESET}'

        est = self.time_estimator
        if est and est.done > 0 and est.done % 10 == 0:
            speed = est.speed_str()
            pct = min(100, int(est.done * 100 / est.total)) if est.total > 0 else 0
            msg += (
                f'\n  {CYAN}{SYM_CHART} {est.done}/{est.total} ({pct}%)'
                f' · {speed}'
                f' · {SYM_FLAG} Hora estimada de finalización: {BOLD}{est.eta_full_str()}{RESET}'
            )
        print(msg)

    async def check_server_online(self, url: Optional[str] = None) -> bool:
        target = url or self.base_url
        if not target:
            print('[WARN] Check-server omitido: no hay URL de sitio definida aún.')
            return False
        try:
            page = await self.browser_manager.new_page()
            await page.goto(target, timeout=PAGE_NAVIGATION_TIMEOUT, wait_until='domcontentloaded')
            await self._wait_for_page_ready(page)
            print(f'[OK] Servidor online: {target}')
            await page.close()
            return True
        except Exception as exc:
            print(f'[WARN] Servidor no responde: {target} ({exc})')
            return False

# ── sincronización del índice tras operación sobre archivo ────────────────────

def _sync_index_after_file_op(
    csv_path: str,
    output_dir: str,
    mode: str,
    mgr: 'CsvFileManager',  # noqa: F821
) -> None:
    """Lee el CSV resultante y actualiza el _index.json correspondiente.

    Extrae sede_slug y estado_slug del path del archivo para localizar el índice.
    Si el archivo fue eliminado (delete vacío), elimina también el índice.
    """
    import csv as _csv
    from worldclass_scraper.modules.utils import slugify
    from pathlib import Path as _Path

    # si el archivo fue eliminado → limpiar el índice
    if not os.path.exists(csv_path):
        p = _Path(csv_path)
        index_path = p.parent / f'{p.stem}_index.json'
        # buscar índice por sede/estado en el directorio reports
        for idx_file in p.parent.glob('*_index.json'):
            try:
                os.remove(idx_file)
            except Exception:
                pass
        return

    # leer el CSV actualizado para reconstruir el índice
    try:
        with open(csv_path, encoding='utf-8-sig', newline='') as fh:
            rows = list(_csv.DictReader(fh))
    except Exception:
        return

    if not rows:
        return

    sede_name  = rows[0].get('Sede', '')
    estado_name = rows[0].get('Estado_Contrato', '')
    if not sede_name or not estado_name:
        return

    sede_slug   = slugify(sede_name)
    estado_slug = slugify(estado_name)
    contratos   = [r.get('Numero_Contrato', '').strip() for r in rows if r.get('Numero_Contrato', '').strip()]

    # leer índice existente para preservar ultima_pagina / total_paginas
    from worldclass_scraper.modules.exporters import ExcelExporter, ExportOrchestrator
    orch = ExportOrchestrator(ExcelExporter(output_dir), output_dir)
    idx  = orch.read_index(sede_slug, estado_slug, mode)

    orch.write_index(
        sede_slug=sede_slug,
        estado_slug=estado_slug,
        mode=mode,
        ultima_pagina=idx.get('ultima_pagina', 0),
        total_paginas=idx.get('total_paginas', 0),
        contratos=contratos,
    )


# ── función main (punto de entrada programático) ──────────────────────────────

async def main(
    mode: str = MODO,
    headless: bool = HEADLESS,
    timing_factor: float = TIMING_FACTOR,
    log_dir: str = LOG_DIR,
    output_dir: str = OUTPUT_DIR,
    contract_url: str = '',
    estado: str = '',
    sede: str = '',
    export_csv: Optional[bool] = None,
    export_xlsx: Optional[bool] = None,
    check_server: bool = False,
    limit: int = 0,
    resume: bool = False,
    fecha_inicio: str = '',
    fecha_fin: str = '',
    update_file: str = '',
    add_file: str = '',
    delete_file: str = '',
) -> None:
    print('WORLD CLASS SCRAPER - Extracción de Contratos')
    _start_ts = time.monotonic()

    if export_csv is None and export_xlsx is None:
        export_csv = EXPORT_CSV
        export_xlsx = EXPORT_XLSX
    else:
        export_csv = bool(export_csv)
        export_xlsx = bool(export_xlsx)

    summary_logger = ScraperLogger(log_dir)
    summary_logger.summary(
        f'START | modo={mode} | contract_url={contract_url}'
        f' | export_csv={export_csv} | export_xlsx={export_xlsx}'
        f' | limit={limit if limit else "todos"}'
        f' | resume={resume}'
        f' | fecha_inicio={fecha_inicio or "default"}'
        f' | fecha_fin={fecha_fin or "default"}'
    )

    scraper = AsyncWorldClassScraper(
        base_url='',
        email=EMAIL,
        password=PASSWORD,
        headless=headless,
        timing_factor=timing_factor,
        log_dir=log_dir,
        output_dir=output_dir,
    )
    scraper.print_dashboard(mode, contract_url, estado, sede, export_csv, export_xlsx,
                            fecha_inicio, fecha_fin, timing_factor, limit)
    await scraper.start()

    if resume:
        sitios_preview = (
            SITIOS if mode == 'todos' else [s for s in SITIOS if s['nombre'] == mode]
        )
        scraper.print_resume_progress(sitios_preview, estado, sede, mode)

    if check_server:
        sitio_cfg = next((s for s in SITIOS if s['nombre'] == mode), None)
        if sitio_cfg:
            scraper.base_url = sitio_cfg['base_url']
            if not await scraper.check_server_online(scraper.base_url):
                print('[WARN] El servidor no respondió, el scraper intentará continuar de todas formas.')
        else:
            print('[WARN] Check-server omitido: modo no encontrado en SITIOS.')
    else:
        print('[INFO] Check-server deshabilitado, iniciando sin verificación de servidor.')

    datos_globales: List[Dict[str, Any]] = []

    try:
        if contract_url:
            sitio_cfg = next((s for s in SITIOS if s['nombre'] == mode), None)
            if sitio_cfg is None:
                print(f"✗ Sitio '{mode}' no encontrado en SITIOS. Verifica config.py.")
                return

            scraper.current_site = sitio_cfg['nombre']
            scraper.base_url = sitio_cfg['base_url']
            scraper.email = sitio_cfg['email']
            scraper.password = sitio_cfg['password']

            from worldclass_scraper.schemas import get_schema
            try:
                scraper.set_schema(get_schema(sitio_cfg['nombre']))
            except KeyError:
                pass

            print(f'=== {scraper.current_site.upper()} (URL directa) ===')
            print('[PASO 1] Login...')
            if not await scraper.login():
                scraper.logger.error(f'sitio={scraper.current_site} | motivo=login fallido')
                return

            effective_sede = sede or sitio_cfg['filtros'].get('sede', '')
            detail = await scraper.extract_contract_page(contract_url, estado, effective_sede)
            if detail:
                datos_globales.append(detail)
                await scraper.export_site_reports(
                    sitio_cfg, mode=mode, sede_override=effective_sede,
                    rows=datos_globales, export_csv=export_csv, export_xlsx=export_xlsx,
                )
            else:
                print('✗ No se extrajeron datos del contrato directo.')
            return

        sitios_a_procesar = (
            SITIOS if mode == 'todos' else [s for s in SITIOS if s['nombre'] == mode]
        )
        if not sitios_a_procesar:
            print(f"✗ Sitio '{mode}' no encontrado en SITIOS. Verifica config.py.")
            return

        for sitio_cfg in sitios_a_procesar:
            scraper.current_site = sitio_cfg['nombre']
            scraper.base_url = sitio_cfg['base_url']
            scraper.email = sitio_cfg['email']
            scraper.password = sitio_cfg['password']
            scraper.concurrency_ctrl.site_name = sitio_cfg['nombre']

            # configurar el schema del sitio activo
            from worldclass_scraper.schemas import get_schema
            try:
                scraper.set_schema(get_schema(sitio_cfg['nombre']))
            except KeyError:
                pass  # sitio sin schema registrado — extractor queda sin schema
            print(f'=== {scraper.current_site.upper()} ===')
            print('[PASO 1] Login...')
            if not await scraper.login():
                scraper.logger.error(f'sitio={scraper.current_site} | motivo=login fallido')
                continue

            site_filters = sitio_cfg['filtros'].copy()
            if sede:
                site_filters['sede'] = sede
            if fecha_inicio:
                site_filters['fecha_inicial'] = fecha_inicio
            if fecha_fin:
                site_filters['fecha_final'] = fecha_fin

            estados_a_procesar = [estado] if estado else site_filters.get('estados', sitio_cfg.get('estados', []))

            for estado_item in estados_a_procesar:
                print(f'{SYM_ARROW} Estado: {estado_item}')
                await scraper.process_state(
                    estado_item, site_filters,
                    limit=limit, resume=resume, mode=mode,
                )

            datos_globales.extend(scraper.results)

            if scraper.results:
                await scraper.export_site_reports(
                    sitio_cfg, mode=mode,
                    sede_override=site_filters.get('sede', ''),
                    export_csv=export_csv, export_xlsx=export_xlsx,
                )

        if mode == 'todos' and datos_globales:
            saved = await scraper.export_orchestrator.export_combined(
                rows=datos_globales,
                mode=mode,
                filename=EXCEL_COMBINADO_FILENAME,
                export_csv=export_csv,
                export_xlsx=export_xlsx and EXCEL_COMBINADO,
            )
            if saved:
                summary_logger.summary(f"combined_exports={' '.join(saved)} | registros={len(datos_globales)}")

        # ── operaciones sobre archivo existente (post-extracción) ─────────────
        if update_file or add_file or delete_file:
            from worldclass_scraper.modules.exporters import CsvFileManager
            mgr = CsvFileManager(scraper.export_orchestrator)
            target = update_file or add_file or delete_file
            op     = 'update' if update_file else ('add' if add_file else 'delete')

            if not os.path.isabs(target):
                # buscar el archivo en el output_dir si no es ruta absoluta
                found = next(
                    (str(p) for p in Path(output_dir).rglob(target)), None
                )
                if not found:
                    print(f'[ERROR] Archivo no encontrado: {target}')
                else:
                    target = found

            if os.path.exists(target):
                try:
                    if op == 'update':
                        updated, unchanged = mgr.update(target, datos_globales)
                        print(f'{SYM_OK} update-file: {updated} filas actualizadas, {unchanged} sin cambio {SYM_ARROW} {target}')
                        summary_logger.summary(f'update_file | updated={updated} | unchanged={unchanged} | file={target}')
                    elif op == 'add':
                        added, ignored = mgr.add(target, datos_globales)
                        print(f'{SYM_OK} add-file: {added} filas añadidas, {ignored} duplicados ignorados {SYM_ARROW} {target}')
                        summary_logger.summary(f'add_file | added={added} | ignored={ignored} | file={target}')
                    elif op == 'delete':
                        if not fecha_inicio or not fecha_fin:
                            print('[ERROR] --delete-file requiere --fecha-inicio y --fecha-fin')
                        else:
                            deleted, kept = mgr.delete(target, fecha_inicio, fecha_fin)
                            if kept == 0:
                                print(f'{SYM_OK} delete-file: {deleted} filas eliminadas, archivo vacío {SYM_ARROW} eliminado')
                            else:
                                print(f'{SYM_OK} delete-file: {deleted} filas eliminadas, {kept} conservadas {SYM_ARROW} {target}')
                            summary_logger.summary(f'delete_file | deleted={deleted} | kept={kept} | file={target}')

                    # sincronizar _index.json
                    _sync_index_after_file_op(target, output_dir, mode, mgr)

                except Exception as exc:
                    print(f'[ERROR] {op}-file falló: {exc}')
                    summary_logger.summary(f'{op}_file_error={exc} | file={target}')
            elif op != 'delete':
                print(f'[ERROR] Archivo destino no existe: {target}')

    finally:
        await scraper.stop()
        summary_logger.summary(
            f"END | modo={mode} | extraidos={scraper.stats['extracted']}"
            f" | errores={scraper.stats['errors']} | skips={scraper.stats['skips']}"
        )
        export_label = (
            'CSV + XLSX' if export_csv and export_xlsx
            else 'CSV' if export_csv
            else 'XLSX' if export_xlsx
            else '[ninguno]'
        )
        elapsed = time.monotonic() - _start_ts
        elapsed_str = f'{int(elapsed // 3600)}h {int((elapsed % 3600) // 60)}m {int(elapsed % 60)}s'
        total_proc = scraper.stats.get('processed', 0)
        speed = f'{total_proc / elapsed:.1f} contrato(s)/min' if elapsed > 0 and total_proc > 0 else '—'
        print('=' * 62)
        print('EJECUCIÓN FINALIZADA')
        print(f"  Modo         : {mode}")
        print(f"  Extraídos    : {scraper.stats['extracted']}")
        print(f"  Errores      : {scraper.stats['errors']}")
        print(f"  Skips        : {scraper.stats['skips']}")
        print(f"  Tiempo total : {elapsed_str}")
        print(f"  Velocidad    : {speed}")
        print(f"  Export       : {export_label}")
        print(f"  Output       : {scraper.output_dir}")
        print(f"  Logs         : {scraper.log_dir}")
        print('=' * 62)
