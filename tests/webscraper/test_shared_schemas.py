from webscraper.shared.schemas import SearchRequest, SearchResponse, ScraperInfo


class TestSearchRequest:
    def test_minimal(self):
        r = SearchRequest(scraper="sri", params={})
        assert r.scraper == "sri"
        assert r.params == {}

    def test_with_params(self):
        r = SearchRequest(scraper="cheapoair", params={"origin": "JFK"})
        assert r.params["origin"] == "JFK"


class TestSearchResponse:
    def test_minimal(self):
        r = SearchResponse(job_id="", status="done", scraper="sri", message="ok")
        assert r.status == "done"


class TestScraperInfo:
    def test_minimal(self):
        i = ScraperInfo(name="sri", label="SRI", version="1.0", available=True)
        assert i.name == "sri"
        assert i.available is True
