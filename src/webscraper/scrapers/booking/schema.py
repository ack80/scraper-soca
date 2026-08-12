from dataclasses import dataclass


@dataclass
class BookingSchema:
    base_url: str = "https://www.booking.com"
    search_url: str = "https://www.booking.com/searchresults.html"

    destination_input: str = 'input[name="ss"]'
    date_picker_trigger: str = (
        'button[data-testid="date-display-field-start"], '
        '[data-testid="searchbox-dates-container"]'
    )
    checkin_date: str = 'td[data-date="{checkin}"]'
    checkout_date: str = 'td[data-date="{checkout}"]'
    submit_btn: str = (
        'button[type="submit"][name="sb-search-submit"], '
        'button[data-testid="searchbox-submit-button"]'
    )

    guest_btn: str = (
        'button[data-testid="occupancy-config"], '
        '[data-testid="searchbox-guest-select-container"]'
    )
    adults_plus: str = 'button[aria-label*="adult" i][aria-label*="increase" i]'

    result_cards: str = (
        'div[data-testid="property-card"], '
        '[data-testid="search-result"]'
    )
    card_title: str = '[data-testid="title"]'
    card_price: str = '[data-testid="price-and-discounted-price"]'
    card_score: str = (
        'div[data-testid="review-score"], '
        '[data-testid="rating-score"]'
    )
    next_page: str = 'button[aria-label*="Next page"]'
