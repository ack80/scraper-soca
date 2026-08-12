from webscraper.scrapers.cheapoair.schema import CheapOairSchema, AuthMode


class TestCheapOairSchema:
    def test_default_urls(self):
        s = CheapOairSchema()
        assert "cheapoair.com" in s.base_url
        assert s.login_url.startswith("https")

    def test_selectors_present(self):
        s = CheapOairSchema()
        assert s.continue_google
        assert s.origin_input
        assert s.destination_input


class TestAuthMode:
    def test_enum_values(self):
        assert AuthMode.GOOGLE.value == "google"
        assert AuthMode.FACEBOOK.value == "facebook"
