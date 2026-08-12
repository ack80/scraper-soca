from dataclasses import dataclass
from enum import StrEnum


class AuthMode(StrEnum):
    GOOGLE = "google"
    FACEBOOK = "facebook"


@dataclass
class CheapOairSchema:
    base_url: str = "https://www.cheapoair.com"
    login_url: str = "https://www.cheapoair.com/myaccount/login"

    # — selectores login —
    signin_btn: str = (
        'a[href*="/myaccount/login"], button:has-text("Sign In"), '
        '[data-testid="signin-link"]'
    )
    continue_google: str = (
        'button:has-text("Google"), '
        'button:has-text("Continue with Google"), '
        'div:has-text("Google") >> nth=0'
    )
    continue_facebook: str = (
        'button:has-text("Facebook"), '
        'button:has-text("Continue with Facebook")'
    )

    # — selectores post-login (para detectar sesión activa) —
    logged_indicator: str = (
        '[data-testid="my-account"], '
        'a[href*="/myaccount/dashboard"], '
        'a:has-text("My Account")'
    )
    user_menu: str = '[data-testid="user-menu"], .user-menu, .account-menu'

    # — selectores de búsqueda de vuelos —
    origin_input: str = '#origin, input[aria-label*="origin"], input[aria-label*="From"]'
    destination_input: str = (
        '#destination, input[aria-label*="destination"], '
        'input[aria-label*="To"]'
    )
    depart_date: str = '#departDate, input[aria-label*="depart"], input[placeholder*="Depart"]'
    return_date: str = '#returnDate, input[aria-label*="return"], input[placeholder*="Return"]'
    search_btn: str = 'button:has-text("Search"), button:has-text("Find"), button[type="submit"]'
