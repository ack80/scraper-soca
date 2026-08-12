"""CLI para scraper SRI.

Uso:
    python -m webscraper.scrapers.sri.cli --empresa rapivisa --init
    python -m webscraper.scrapers.sri.cli --empresa rapivisa --ano 2026 --mes 7 --tipo 1

Los parámetros de búsqueda (--ano, --mes, --tipo, --dia, --output) se pueden
proveer por CLI o por config (.env: SRI_ANO, SRI_MES, SRI_TIPO, SRI_DIA,
SRI_OUTPUT_DIR). Sin ellos el comando falla con error claro.
"""

import argparse
import asyncio
import os
import sys

from webscraper.scrapers.sri.scraper import SriScraper, clean_profile_state
from webscraper.shared.config import settings


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Descargar PDFs (RIDE) del SRI")
    p.add_argument("--empresa", required=True, help="Nombre de empresa (según .env)")
    p.add_argument("--init", action="store_true", help="Inicializar perfil Chrome")
    p.add_argument("--perfil", default=None, help="Ruta al perfil Chrome")
    p.add_argument("--ano", default=None, help="Año (o config SRI_ANO)")
    p.add_argument("--mes", default=None, help="Mes (o config SRI_MES)")
    p.add_argument("--dia", default=None, help="Día (o config SRI_DIA)")
    p.add_argument("--tipo", default=None, choices=["1", "2", "4", "5", "6"],
                   help="Tipo de comprobante (o config SRI_TIPO)")
    p.add_argument("--output", default=None, help="Carpeta de salida (o config SRI_OUTPUT_DIR)")
    p.add_argument("--print", action="store_true", help="Imprimir PDFs")
    return p


async def main():
    parser = build_parser()
    args = parser.parse_args()

    empresa = args.empresa.strip().upper() if args.empresa else ""
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    if empresa:
        ruc = os.environ.get(f"{empresa}_SRI_RUC", "").strip()
        password = os.environ.get(f"{empresa}_SRI_PASSWORD", "").strip()
    else:
        ruc = os.environ.get("SRI_RUC", "").strip()
        password = os.environ.get("SRI_PASSWORD", "").strip()

    if not ruc or not password:
        print("Error: usa --empresa o define SRI_RUC/SRI_PASSWORD en .env")
        sys.exit(1)

    scraper = SriScraper()
    scraper.ruc = ruc
    scraper.password = password

    emp = args.empresa.strip()
    perfil = args.perfil or os.path.join(settings.profile_dir, emp)

    if args.init:
        print("Modo init — abriendo navegador para asentar perfil...")
        clean_profile_state(perfil)
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(
                user_data_dir=perfil,
                headless=False,
                args=[
                    "--no-sandbox",
                    "--disable-blink-features=AutomationControlled",
                    "--disable-session-crashed-bubble",
                    "--disable-infobars",
                ],
                viewport={"width": 1366, "height": 768},
            )
            page = ctx.pages[0] if ctx.pages else await ctx.new_page()
            ok = await scraper._login(page)
            if ok:
                ok = await scraper._navegar(page, ctx)
            if ok:
                print("\n  Navegador listo. Presioná Enter para cerrar y guardar el perfil.")
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, input)
            await ctx.close()
            print("Perfil guardado.")
        return

    ano = args.ano or settings.sri_ano
    mes = args.mes or settings.sri_mes
    dia = args.dia or settings.sri_dia
    tipo = args.tipo or settings.sri_tipo

    faltantes = [
        etiqueta for valor, etiqueta in
        ((ano, "--ano / SRI_ANO"), (mes, "--mes / SRI_MES"),
         (tipo, "--tipo / SRI_TIPO"))
        if not valor
    ]
    if faltantes:
        print(f"Error: faltan parámetros de búsqueda: {', '.join(faltantes)}")
        sys.exit(1)

    output_base = args.output or os.environ.get("SRI_OUTPUT_DIR") or settings.sri_output_dir

    result = await scraper.search({
        "empresa": emp,
        "ano": ano,
        "mes": mes,
        "dia": dia or "Todos",
        "tipo": tipo,
    })

    if result is None or not result.data:
        print("Sin resultados.")
        await scraper.close()
        return

    print(f"\n{len(result.data)} comprobantes encontrados")
    for f in result.data[:3]:
        print(f"  {f['nro']}. {f['emisor_razon'][:40]} — ${f['total']}")

    pdfs = await scraper.download(result.data)
    scraper.schema.output_base = output_base
    csv_path = await scraper.export(result.data)
    await scraper.close()

    print(f"\nPDFs descargados: {len(pdfs)}")
    print(f"CSV: {csv_path}")


def sync_main():
    asyncio.run(main())


if __name__ == "__main__":
    sync_main()
