import asyncio

GOOGLE_EMAIL_INPUT = 'input[name="identifier"], input[type="email"], input#identifierId'
GOOGLE_EMAIL_NEXT = '#identifierNext, button:has-text("Next"), button:has-text("Siguiente")'
GOOGLE_PASSWORD_INPUT = 'input[type="password"]'
GOOGLE_PASSWORD_NEXT = '#passwordNext, button:has-text("Next"), button:has-text("Siguiente")'
GOOGLE_RECAPTCHA = '#captcha-form, div[role="presentation"] iframe[src*="recaptcha"]'
GOOGLE_CONSENT = (
    '#submit_approve_access, '
    'button:has-text("Continue"), '
    'button:has-text("Accept"), '
    'button:has-text("Allow"), '
    'button:has-text("Confirm"), '
    'button[jsname="tWTn7e"], '
    'div[role="button"]:has-text("Continue")'
)


async def _type_and_submit(page, field_sel: str, value: str, next_sel: str) -> bool:
    for _ in range(30):
        el = await page.query_selector(field_sel)
        if el:
            await el.click()
            await asyncio.sleep(0.5)
            await el.type(value, delay=50)
            await asyncio.sleep(1)

            btn = await page.query_selector(next_sel)
            if btn:
                await btn.click()
                return True
        await asyncio.sleep(1)
    return False


async def _wait_for_password(page) -> bool:
    for _ in range(20):
        pws = await page.query_selector_all('input[type="password"]')
        for pw in pws:
            if await pw.is_visible():
                return True
        if "accounts.google.com" not in page.url:
            return True
        await asyncio.sleep(1)
    return False


async def login_with_google(page, email: str, password: str, *, timeout: int = 60000) -> bool:
    google_page = None
    if "accounts.google.com" in page.url:
        google_page = page
    else:
        pages_before = len(page.context.pages)
        await asyncio.sleep(2)
        for _ in range(20):
            await asyncio.sleep(1)
            if len(page.context.pages) > pages_before:
                for p in page.context.pages:
                    if "accounts.google.com" in p.url:
                        google_page = p
                        break
            if "accounts.google.com" in page.url:
                google_page = page
            if google_page is not None:
                break

    if google_page is None:
        print("  ⚠ No se detectó la ventana de Google. Modo manual.")
        return False

    print("  ✔ Ventana de Google detectada, automatizando login...")

    ok = await _type_and_submit(google_page, GOOGLE_EMAIL_INPUT, email, GOOGLE_EMAIL_NEXT)
    if not ok:
        print("  ⚠ No se encontró el campo de email. Modo manual.")
        return False

    await asyncio.sleep(3)

    captcha = await google_page.query_selector(GOOGLE_RECAPTCHA)
    if captcha:
        print("  ⚠ Google solicitó verificación adicional (CAPTCHA/2FA).")
        print("    Completala en el navegador y presioná Enter.")
        return False

    pw_found = await _wait_for_password(google_page)
    if not pw_found:
        print("  ⚠ No apareció el campo de contraseña. Modo manual.")
        return False

    if "accounts.google.com" not in google_page.url:
        print("  ✔ Email aceptado, redirigido fuera de Google (ya autenticado)")
        return True

    ok = await _type_and_submit(google_page, GOOGLE_PASSWORD_INPUT, password, GOOGLE_PASSWORD_NEXT)
    if not ok:
        print("  ⚠ No se encontró el campo de contraseña. Modo manual.")
        return False

    for _ in range(30):
        await asyncio.sleep(1)
        try:
            if google_page.is_closed():
                print("  ✔ Google login completado (popup cerrado)")
                return True
            if "accounts.google.com" not in google_page.url:
                print("  ✔ Google login completado")
                return True
            btn = await google_page.query_selector(GOOGLE_CONSENT)
            if btn:
                await btn.click()
                print("  ✔ Consentimiento aceptado")
                await asyncio.sleep(2)
        except Exception:
            if google_page.is_closed():
                print("  ✔ Google login completado (popup cerrado)")
                return True
            return True

    print("  ⚠ Tiempo de espera agotado. Verificá el navegador.")
    return False
