"""Inspecciona una página de contrato para diagnosticar extracción vacía.

Detecta automáticamente worldclass vs discovery desde la URL.

Uso:
    uv run python scripts/debug_contract.py --url https://worldclass.systemsoca.com/vercontrato/3636
    uv run python scripts/debug_contract.py --url https://discovery.systemsoca.com/vercontrato/87 --estado CASH --sede "DC - MORERIA"
"""
import asyncio
import argparse
import os
import sys

from dotenv import load_dotenv

from webscraper.scrapers.systemsoca.schema import BaseTenant
from webscraper.scrapers.systemsoca.tenants.worldclass import WorldclassTenant
from webscraper.scrapers.systemsoca.tenants.discovery import DiscoveryTenant
from webscraper.scrapers.systemsoca.extractors import ContractExtractor
from webscraper.shared.auth.form_auth import FormAuth
from webscraper.shared.config import settings


TENANTS: dict[str, type[BaseTenant]] = {
    "worldclass": WorldclassTenant,
    "discovery": DiscoveryTenant,
}


def detect_tenant(url: str) -> BaseTenant:
    for name, cls in TENANTS.items():
        if name in url.lower():
            return cls()
    return WorldclassTenant()


async def inspect(url: str, estado: str, sede: str) -> None:
    load_dotenv()

    tenant = detect_tenant(url)
    base_url = tenant.base_url
    email = tenant.email
    password = tenant.password

    print(f"Tenant detectado : {tenant.name}")
    print(f"Base URL         : {base_url}")
    print(f"Email            : {email}")

    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            user_data_dir=os.path.join(settings.profile_dir, f"systemsoca_{tenant.name}"),
            headless=settings.playwright_headless,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
            viewport={"width": 1366, "height": 768},
        )
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()

        auth = FormAuth(
            base_url=base_url,
            email_sel=tenant.selectors["email"],
            password_sel=tenant.selectors["password"],
            submit_sel=tenant.selectors["submit"],
            logged_indicator=tenant.selectors["contrato_link"],
        )

        ok = await auth.login(page, {"email": email, "password": password})
        if not ok:
            print("[ERROR] No se pudo autenticar")
            await ctx.close()
            return
        print("Autenticado ✓")

        print(f"\nNavegando a: {url}")
        await page.goto(url, wait_until="domcontentloaded")
        try:
            await page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass

        current_url = page.url
        title = await page.title()
        body = (await page.locator("body").text_content()) or ""

        print(f"URL final  : {current_url}")
        print(f"Título     : {title}")
        print(f"Body(300)  : {body[:300].strip()}")
        print()

        inputs = await page.locator("input[placeholder]").all()
        print(f"Inputs con placeholder: {len(inputs)}")
        for inp in inputs[:10]:
            ph = await inp.get_attribute("placeholder")
            val = await inp.input_value()
            print(f"  [{ph}] = {repr(val)}")

        headers = await page.locator(".card-header").all()
        print(f"\nCard headers: {len(headers)}")
        for h in headers[:3]:
            txt = await h.text_content()
            print(f"  {txt[:80].strip()}")

        print("\n--- Extracción con ContractExtractor ---")
        extractor = ContractExtractor(tenant)
        detail = await extractor.extract(page, url, estado, sede)
        if detail:
            for k, v in detail.items():
                if v:
                    print(f"  {k:<35}: {repr(v)}")
            empty = [k for k, v in detail.items() if not v]
            if empty:
                print(f"\n  Campos vacíos: {empty}")
        else:
            print("  → detail = None (página no reconocida)")
            html_path = f"output/debug/debug_contract_{url.split('/')[-1]}.html"
            os.makedirs("output/debug", exist_ok=True)
            with open(html_path, "w", encoding="utf-8") as fh:
                fh.write(await page.content())
            print(f"  → HTML guardado en {html_path}")

        await ctx.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True, help="URL del contrato a inspeccionar")
    parser.add_argument("--estado", default="CASH")
    parser.add_argument("--sede", default="")
    args = parser.parse_args()
    asyncio.run(inspect(args.url, args.estado, args.sede))


if __name__ == "__main__":
    main()
