"""Schema del scraper CheapOair — Vuelos y Hoteles."""
from __future__ import annotations

from enum import StrEnum

from webscraper.shared.schema import BaseScraperSchema, ExtractType, FieldSpec


class AuthMode(StrEnum):
    GOOGLE   = "google"
    FACEBOOK = "facebook"


class CheapOairSchema(BaseScraperSchema):
    """Schema del sitio CheapOair."""

    @property
    def name(self) -> str:
        return "cheapoair"

    @property
    def base_url(self) -> str:
        return "https://www.cheapoair.com"

    @property
    def login_url(self) -> str:
        return "https://www.cheapoair.com/myaccount/login"

    @property
    def selectors(self) -> dict[str, str]:
        return {
            # login
            "signin_btn":      (
                'a[href*="/myaccount/login"], button:has-text("Sign In"), '
                '[data-testid="signin-link"]'
            ),
            "continue_google": (
                'button:has-text("Google"), '
                'button:has-text("Continue with Google"), '
                'div:has-text("Google") >> nth=0'
            ),
            "continue_facebook": (
                'button:has-text("Facebook"), '
                'button:has-text("Continue with Facebook")'
            ),
            # sesión activa
            "logged_indicator": (
                '[data-testid="my-account"], '
                'a[href*="/myaccount/dashboard"], '
                'a:has-text("My Account")'
            ),
            "user_menu": '[data-testid="user-menu"], .user-menu, .account-menu',
            # búsqueda de vuelos
            "origin":      '#origin, input[aria-label*="origin"], input[aria-label*="From"]',
            "destination": (
                '#destination, input[aria-label*="destination"], '
                'input[aria-label*="To"]'
            ),
            "depart_date": '#departDate, input[aria-label*="depart"], input[placeholder*="Depart"]',
            "return_date": '#returnDate, input[aria-label*="return"], input[placeholder*="Return"]',
            "search_btn":  'button:has-text("Search"), button:has-text("Find"), button[type="submit"]',
        }

    # ── compatibilidad legacy (acceso por atributo) ───────────────────────────

    @property
    def continue_google(self) -> str:      return self.selectors["continue_google"]
    @property
    def logged_indicator(self) -> str:     return self.selectors["logged_indicator"]
    @property
    def origin_input(self) -> str:         return self.selectors["origin"]
    @property
    def destination_input(self) -> str:    return self.selectors["destination"]
    @property
    def depart_date(self) -> str:          return self.selectors["depart_date"]
    @property
    def return_date(self) -> str:          return self.selectors["return_date"]
    @property
    def search_btn(self) -> str:           return self.selectors["search_btn"]

    # ── campos de resultado ───────────────────────────────────────────────────

    @property
    def fields(self) -> list[FieldSpec]:
        return [
            FieldSpec("origin",      required=True,  extract_type=ExtractType.COMPUTED),
            FieldSpec("destination", required=True,  extract_type=ExtractType.COMPUTED),
            FieldSpec("depart_date", required=True,  extract_type=ExtractType.COMPUTED),
            FieldSpec("airline",     required=False, extract_type=ExtractType.CSS_TEXT),
            FieldSpec("price",       required=False, extract_type=ExtractType.CSS_TEXT),
            FieldSpec("duration",    required=False, extract_type=ExtractType.CSS_TEXT),
            FieldSpec("stops",       required=False, extract_type=ExtractType.CSS_TEXT),
        ]
