"""CLI para CheapOair.

Uso:
    python -m webscraper.scrapers.cheapoair.cli --init
    python -m webscraper.scrapers.cheapoair.cli --origin JFK --destination LAX --depart 2026-08-15
"""

import argparse
import asyncio
import json
import sys

from webscraper.scrapers.cheapoair.scraper import CheapOairScraper


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Scraper de CheapOair")
    p.add_argument("--init", action="store_true", help="Inicializar perfil Chrome (login manual)")
    p.add_argument("--origin", default="", help="Ciudad/aeropuerto origen")
    p.add_argument("--destination", default="", help="Ciudad/aeropuerto destino")
    p.add_argument("--depart", default="", help="Fecha ida (YYYY-MM-DD)")
    p.add_argument("--return-date", default="", help="Fecha vuelta (YYYY-MM-DD)")
    p.add_argument("--perfil", default=None, help="Ruta al perfil Chrome (opcional)")
    return p


async def main():
    parser = build_parser()
    args = parser.parse_args()

    scraper = CheapOairScraper()

    perfil = args.perfil or scraper.profile_dir

    if args.init:
        print("Modo init — abriendo navegador para autenticar en CheapOair...")
        print("  (Si hay credenciales en .env, se intentará login automático con Google)")
        print()

        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(
                user_data_dir=perfil,
                headless=False,
                args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
                viewport={"width": 1366, "height": 768},
            )
            page = ctx.pages[0] if ctx.pages else await ctx.new_page()

            ok = await scraper._login(page)
            if not ok:
                print("\n  Completá el login en el navegador y presioná Enter para guardar.")
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, input)

            await ctx.close()
            print(f"Perfil guardado en: {perfil}")
        return

    ok = await scraper.validate()
    if not ok:
        print("Error: ejecutá primero --init para autenticar")
        sys.exit(1)

    result = await scraper.search({
        "origin": args.origin,
        "destination": args.destination,
        "depart_date": args.depart,
        "return_date": args.return_date,
    })

    if result is None:
        print("Sin resultados o sesión expirada")
        sys.exit(1)

    print(f"\n{len(result.data)} resultados")
    for item in result.data:
        print(json.dumps(item, indent=2, ensure_ascii=False))


def sync_main():
    asyncio.run(main())


if __name__ == "__main__":
    sync_main()
