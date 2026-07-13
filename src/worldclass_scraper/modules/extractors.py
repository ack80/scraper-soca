"""Extracción de campos de la página HTML de un contrato.

Responsabilidad única: dado un schema y una página Playwright,
extraer los valores de cada campo declarado en el schema.

No conoce nada de paginación, exportación ni de qué sitio se trata.
El schema le dice QUÉ extraer y CÓMO validarlo.
"""
from __future__ import annotations

import os
import re
from typing import Any, Dict, Optional

from playwright.async_api import Page

from worldclass_scraper.modules.schema import BaseContractSchema, ExtractType


class ContractExtractor:
    """Extrae los campos de un contrato usando el schema del sitio como guía."""

    def __init__(
        self,
        schema: BaseContractSchema,
        output_dir: str = 'output',
        debug: bool = False,
    ) -> None:
        self.schema     = schema
        self.output_dir = output_dir
        self.debug      = debug

    # ── API pública ───────────────────────────────────────────────────────────

    async def extract(
        self,
        page: Page,
        url: str,
        estado: str,
        sede: str = '',
    ) -> Optional[Dict[str, Any]]:
        """Extrae todos los campos declarados en el schema.

        Retorna el dict con los datos o None si el schema considera inválido
        el resultado (campos required vacíos).
        """
        body_text = await page.locator('body').text_content() or ''

        # valores computados una sola vez para evitar re-evaluar JS
        _numero     = await self._extract_numero(page)
        _fecha      = self._extract_fecha_creacion(body_text)
        _cuota_ini  = await self._extract_cuota_inicial(page)
        _saldos     = await self._extract_saldos(page)
        _comentario = await self._extract_comment(page)

        datos: Dict[str, Any] = {}

        for field in self.schema.fields:
            ext = field.extract_type

            if ext == ExtractType.COMPUTED:
                if field.name == 'Numero_Contrato':
                    datos[field.name] = _numero
                elif field.name == 'Sede':
                    datos[field.name] = self.schema.normalize_sede(sede)
                elif field.name == 'Estado_Contrato':
                    datos[field.name] = self.schema.normalize_estado(estado)
                elif field.name == 'Cuota_Inicial':
                    datos[field.name] = _cuota_ini
                else:
                    datos[field.name] = ''

            elif ext == ExtractType.FECHA_CREACION:
                datos[field.name] = _fecha

            elif ext == ExtractType.INPUT:
                datos[field.name] = await self._input_value(
                    page, f'input[placeholder="{field.placeholder}"]', field.index
                )

            elif ext == ExtractType.TEXT_REGEX:
                try:
                    m = re.search(field.pattern, body_text, re.IGNORECASE)
                    datos[field.name] = m.group(1).strip() if m else ''
                except Exception:
                    datos[field.name] = ''

            elif ext == ExtractType.SALDO:
                key = f'{field.saldo_label}_{field.saldo_part}'
                datos[field.name] = _saldos.get(key, '')

            elif ext == ExtractType.COMMENT:
                datos[field.name] = _comentario

            else:
                datos[field.name] = ''

        datos['url'] = url

        if not self.schema.is_valid(datos):
            return None

        return datos

    # ── extractores internos ──────────────────────────────────────────────────

    async def _input_value(self, page: Page, selector: str, index: int = 0) -> str:
        try:
            handles = await page.query_selector_all(selector)
            if len(handles) > index:
                return await handles[index].input_value()
        except Exception:
            pass
        return ''

    async def _extract_numero(self, page: Page) -> str:
        try:
            return await page.evaluate(r'''() => {
                const pattern = /([A-Z]{2,6}-?\d+)/i;
                const header = document.querySelector('.card-header strong');
                if (header) {
                    const m = header.textContent.match(pattern);
                    if (m) return m[1].toUpperCase();
                }
                const strongs = Array.from(document.querySelectorAll('strong'));
                for (const s of strongs) {
                    if (s.textContent.includes('Contrato')) {
                        const m = s.textContent.match(pattern);
                        if (m) return m[1].toUpperCase();
                    }
                }
                const m2 = document.title.match(pattern);
                if (m2) return m2[1].toUpperCase();
                return '';
            }''')
        except Exception:
            return ''

    @staticmethod
    def _extract_fecha_creacion(body_text: str) -> str:
        meses = {
            'ENERO': 1, 'FEBRERO': 2, 'MARZO': 3, 'ABRIL': 4, 'MAYO': 5, 'JUNIO': 6,
            'JULIO': 7, 'AGOSTO': 8, 'SEPTIEMBRE': 9, 'OCTUBRE': 10, 'NOVIEMBRE': 11, 'DICIEMBRE': 12,
        }
        try:
            m = re.search(r'Fecha de Creacion[:\s]+([^\n]+)', body_text, re.IGNORECASE)
            if m:
                mf = re.search(r'(\d+)\s+DE\s+(\w+)\s+DE\s+(\d+)', m.group(1), re.IGNORECASE)
                if mf:
                    d = int(mf.group(1))
                    mes_n = mf.group(2).upper()
                    a = int(mf.group(3))
                    return f"{d:02d}/{meses.get(mes_n, 1):02d}/{a % 100:02d}"
                return m.group(1).strip()
        except Exception:
            pass
        return ''

    async def _extract_cuota_inicial(self, page: Page) -> str:
        try:
            return await page.evaluate('''() => {
                const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                let node;
                while (node = walker.nextNode()) {
                    if (node.textContent.trim() === 'Cuota Inicial') {
                        let p = node.parentElement;
                        for (let i = 0; i < 5; i++) {
                            if (!p || p.tagName === 'BODY') break;
                            const inp = p.querySelector('input[type="number"]');
                            if (inp && inp.value) return inp.value;
                            p = p.parentElement;
                        }
                    }
                }
                return '';
            }''')
        except Exception:
            return ''

    async def _extract_saldos(self, page: Page) -> dict[str, str]:
        """Extrae cuotas y fechas de Saldo Inicial y Saldo Restante."""
        try:
            result = await page.evaluate('''() => {
                function seccion(texto) {
                    const strongs = Array.from(document.querySelectorAll('strong'));
                    for (const s of strongs) {
                        if (s.textContent.includes(texto)) {
                            let p = s.parentElement;
                            for (let i = 0; i < 10; i++) {
                                if (!p) break;
                                const num  = p.querySelector('input[type="number"]');
                                const date = p.querySelector('input[type="date"]');
                                if (num && date) return { cuotas: num.value || '', fecha: date.value || '' };
                                p = p.parentElement;
                            }
                        }
                    }
                    return { cuotas: '', fecha: '' };
                }
                return { inicial: seccion('Saldo Inicial'), restante: seccion('Saldo Restante') };
            }''')
            return {
                'Saldo Inicial_cuotas':   result['inicial']['cuotas'],
                'Saldo Inicial_fecha':    result['inicial']['fecha'],
                'Saldo Restante_cuotas':  result['restante']['cuotas'],
                'Saldo Restante_fecha':   result['restante']['fecha'],
            }
        except Exception:
            return {}

    async def _extract_comment(self, page: Page) -> str:
        """Intenta textarea primero, luego tabla de comentarios."""
        # textarea
        try:
            value = await page.evaluate('''() => {
                const groups = Array.from(document.querySelectorAll('.form-group'));
                for (const group of groups) {
                    if (group.textContent.includes('Comentario')) {
                        const ta = group.querySelector('textarea');
                        if (ta) return ta.value.trim();
                    }
                }
                const ta = document.querySelector('textarea');
                return ta ? ta.value.trim() : '';
            }''')
            if value:
                return value
        except Exception:
            pass

        # tabla de comentarios
        try:
            return await page.evaluate(r'''() => {
                function normalize(text) {
                    return text ? text.toString().trim().replace(/\s+/g, ' ') : '';
                }
                const tables = Array.from(document.querySelectorAll('table'));
                for (const table of tables) {
                    const headers = Array.from(table.querySelectorAll('thead th'))
                        .map(th => normalize(th.textContent).toUpperCase());
                    if (!headers.some(h => h.includes('COMENTARIO'))) continue;
                    const commentIndex = headers.findIndex(h => h.includes('COMENTARIO'));
                    const comments = [];
                    for (const row of table.querySelectorAll('tbody tr')) {
                        const cells = Array.from(row.querySelectorAll('td'));
                        if (!cells.length) continue;
                        const cell = (commentIndex >= 0 && commentIndex < cells.length)
                            ? cells[commentIndex] : cells[cells.length - 1];
                        const v = normalize(cell.textContent);
                        if (v) comments.push(v);
                    }
                    if (comments.length) return comments.join(' | ');
                }
                return '';
            }''')
        except Exception:
            return ''
