"""CLI para Systemsoca.

Uso:
    python -m webscraper.scrapers.systemsoca.cli --tenant worldclass
    python -m webscraper.scrapers.systemsoca.cli --tenant discovery --estado CASH --sede "WCG - GUAYAQUIL"
"""

import argparse
import asyncio
import json
import sys

from webscraper.scrapers.systemsoca.scraper import TENANTS, SystemsocaScraper


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Scraper de Systemsoca (contratos)")
    p.add_argument("--tenant", required=True, choices=list(TENANTS.keys()),
                   help="Tenant a procesar: worldclass | discovery")
    p.add_argument("--estado", default="", help="Estado a filtrar (vacío = todos)")
    p.add_argument("--sede", default="", help="Sede a filtrar (vacío = todas)")
    p.add_argument("--limit", type=int, default=0, help="Máximo de contratos")
    p.add_argument("--output-dir", default="output", help="Directorio de salida")
    return p


async def main():
    from dotenv import load_dotenv
    load_dotenv()

    parser = build_parser()
    args = parser.parse_args()

    scraper = SystemsocaScraper()
    result = await scraper.search({
        "tenant": args.tenant,
        "estado": args.estado,
        "sede": args.sede,
        "limit": args.limit,
        "output_dir": args.output_dir,
    })

    if result is None:
        print("Sin resultados")
        sys.exit(1)

    print(f"\n{len(result.data)} contratos extraídos")
    for item in result.data[:3]:
        print(json.dumps(item, indent=2, ensure_ascii=False))
    if len(result.data) > 3:
        print(f"... y {len(result.data) - 3} más")


def sync_main():
    asyncio.run(main())


if __name__ == "__main__":
    sync_main()
