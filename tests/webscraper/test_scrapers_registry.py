from webscraper.scrapers import get, get_all_scrapers, get_routers


class TestRegistry:
    def test_get_sri(self):
        s = get("sri")
        assert s is not None
        assert s.name == "sri"
        assert s.label == "SRI Comprobantes Electrónicos"

    def test_get_cheapoair(self):
        s = get("cheapoair")
        assert s is not None
        assert s.name == "cheapoair"
        assert s.label == "CheapOair — Vuelos y Hoteles"

    def test_get_systemsoca(self):
        s = get("systemsoca")
        assert s is not None
        assert s.name == "systemsoca"

    def test_get_unknown(self):
        assert get("nonexistent") is None

    def test_all_scrapers(self):
        all_s = get_all_scrapers()
        names = {s.name for s in all_s}
        assert "sri" in names
        assert "cheapoair" in names
        assert "systemsoca" in names

    def test_routers(self):
        routers = get_routers()
        prefixes = {r.prefix for r in routers}
        assert "/sri" in prefixes
        assert "/cheapoair" in prefixes
        assert "/flights" in prefixes
        assert "/api/v1/systemsoca" in prefixes
