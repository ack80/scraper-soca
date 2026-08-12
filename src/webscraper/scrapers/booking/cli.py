"""CLI para Booking.com.

Uso:
    python -m webscraper.scrapers.booking.cli --init
    python -m webscraper.scrapers.booking.cli --destination "New York" --checkin 2026-08-15
"""

import argparse
import asyncio
import json
import sys

from webscraper.scrapers.booking.scraper import BookingScraper


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Scraper de Booking.com")
    p.add_argument("--init", action="store_true", help="Inicializar perfil Chrome (login manual)")
    p.add_argument("--destination", default="", help="Ciudad o destino")
    p.add_argument("--checkin", default="", help="Fecha check-in (YYYY-MM-DD)")
    p.add_argument("--checkout", default="", help="Fecha check-out (YYYY-MM-DD)")
    return p


async def main():
    from dotenv import load_dotenv
    load_dotenv()

    parser = build_parser()
    args = parser.parse_args()

    scraper = BookingScraper()

    if args.init:
        print("Modo init — abriendo navegador para autenticar en Booking.com...")
        print("  (Si hay BOOKING_EMAIL/PASSWORD en .env, se intentará login automático)")

        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            ctx = await p.chromium.launch_persistent_context(
                user_data_dir=scraper.profile_dir,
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
                print("\n  ✔ Sesión iniciada. El navegador queda abierto.")
                print("  Cerralo manualmente cuando termines.\n")
            else:
                print("\n  Completá el login en el navegador.")
                print("  Cerralo manualmente cuando termines.\n")

            await asyncio.Event().wait()
        return

    if not args.destination:
        parser.print_help()
        sys.exit(1)

    result = await scraper.search({
        "destination": args.destination,
        "checkin": args.checkin,
        "checkout": args.checkout,
    })

    if result is None:
        print("Sin resultados")
        sys.exit(1)

    print(f"\n{len(result.data)} resultados")
    for item in result.data:
        print(json.dumps(item, indent=2, ensure_ascii=False))


def sync_main():
    asyncio.run(main())


if __name__ == "__main__":
    sync_main()
