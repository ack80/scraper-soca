from webscraper.shared.ports import ScraperResult, DatabasePort, NotifierPort, BrowserPort


class TestScraperResult:
    def test_minimal(self):
        r = ScraperResult(source="test", data=[], files=[], raw=None)
        assert r.source == "test"
        assert r.data == []
        assert r.files == []
        assert r.raw is None

    def test_with_data(self):
        r = ScraperResult(source="sri", data=[{"clave": "123"}], files=["a.pdf"], raw="html")
        assert len(r.data) == 1
        assert r.data[0]["clave"] == "123"

    def test_immutable_fields(self):
        from dataclasses import fields
        f = {f.name for f in fields(ScraperResult)}
        assert f == {"source", "data", "files", "raw"}
