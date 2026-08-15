"""Schema del scraper Booking.com — Hoteles."""
from __future__ import annotations

from webscraper.shared.schema import BaseScraperSchema, ExtractType, FieldSpec


class BookingSchema(BaseScraperSchema):
    """Schema del sitio Booking.com."""

    @property
    def name(self) -> str:
        return "booking"

    @property
    def base_url(self) -> str:
        return "https://www.booking.com"

    @property
    def search_url(self) -> str:
        return "https://www.booking.com/searchresults.html"

    @property
    def selectors(self) -> dict[str, str]:
        return {
            # búsqueda
            "destination":        'input[name="ss"]',
            "date_picker":        (
                'button[data-testid="date-display-field-start"], '
                '[data-testid="searchbox-dates-container"]'
            ),
            # checkin/checkout usan template — el scraper interpola la fecha
            "checkin_template":   'td[data-date="{checkin}"]',
            "checkout_template":  'td[data-date="{checkout}"]',
            "submit":             (
                'button[type="submit"][name="sb-search-submit"], '
                'button[data-testid="searchbox-submit-button"]'
            ),
            "guests_btn":         (
                'button[data-testid="occupancy-config"], '
                '[data-testid="searchbox-guest-select-container"]'
            ),
            "adults_plus":        'button[aria-label*="adult" i][aria-label*="increase" i]',
            # resultados
            "result_cards":       (
                'div[data-testid="property-card"], '
                '[data-testid="search-result"]'
            ),
            "next_page":          'button[aria-label*="Next page"]',
        }

    # ── compatibilidad legacy (acceso por atributo) ───────────────────────────

    @property
    def destination_input(self) -> str:  return self.selectors["destination"]
    @property
    def date_picker_trigger(self) -> str: return self.selectors["date_picker"]
    @property
    def checkin_date(self) -> str:       return self.selectors["checkin_template"]
    @property
    def checkout_date(self) -> str:      return self.selectors["checkout_template"]
    @property
    def submit_btn(self) -> str:         return self.selectors["submit"]
    @property
    def guest_btn(self) -> str:          return self.selectors["guests_btn"]
    @property
    def adults_plus(self) -> str:        return self.selectors["adults_plus"]
    @property
    def result_cards(self) -> str:       return self.selectors["result_cards"]
    @property
    def card_title(self) -> str:         return '[data-testid="title"]'
    @property
    def card_price(self) -> str:         return '[data-testid="price-and-discounted-price"]'
    @property
    def card_score(self) -> str:         return (
        'div[data-testid="review-score"], [data-testid="rating-score"]'
    )
    @property
    def next_page(self) -> str:          return self.selectors["next_page"]

    # ── campos de resultado ───────────────────────────────────────────────────

    @property
    def fields(self) -> list[FieldSpec]:
        return [
            FieldSpec("name",        required=True,  extract_type=ExtractType.CSS_TEXT,
                      css_selector='[data-testid="title"]'),
            FieldSpec("price",       required=False, extract_type=ExtractType.CSS_TEXT,
                      css_selector='[data-testid="price-and-discounted-price"]'),
            FieldSpec("score",       required=False, extract_type=ExtractType.CSS_TEXT,
                      css_selector='div[data-testid="review-score"]'),
            FieldSpec("destination", required=True,  extract_type=ExtractType.COMPUTED),
            FieldSpec("checkin",     required=True,  extract_type=ExtractType.COMPUTED),
            FieldSpec("checkout",    required=True,  extract_type=ExtractType.COMPUTED),
        ]
