from webscraper.scrapers.booking.schema import BookingSchema


class TestBookingSchema:
    def test_default_urls(self):
        s = BookingSchema()
        assert "booking.com" in s.base_url
        assert "searchresults" in s.search_url

    def test_selectors_present(self):
        s = BookingSchema()
        assert s.destination_input
        assert s.submit_btn
        assert s.result_cards
        assert s.card_title
        assert s.card_price

    def test_date_format(self):
        s = BookingSchema()
        expected = 'td[data-date="2026-08-15"]'
        assert s.checkin_date.format(checkin="2026-08-15") == expected
