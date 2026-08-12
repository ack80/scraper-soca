import time

from webscraper.shared.auth.jwt import create_token, decode_token


class TestJWT:
    def test_create_and_decode(self):
        payload = {"sub": "admin", "role": "admin"}
        token = create_token(payload, expires_in=3600)
        decoded = decode_token(token)
        assert decoded is not None
        assert decoded["sub"] == "admin"
        assert decoded["role"] == "admin"
        assert "iat" in decoded
        assert "exp" in decoded

    def test_expired_token(self):
        payload = {"sub": "user"}
        token = create_token(payload, expires_in=-1)
        decoded = decode_token(token)
        assert decoded is None

    def test_invalid_signature(self):
        token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiJ9.invalid"
        decoded = decode_token(token)
        assert decoded is None

    def test_malformed_token(self):
        assert decode_token("") is None
        assert decode_token("a.b") is None
        assert decode_token("a.b.c.d") is None

    def test_different_payloads(self):
        t1 = create_token({"sub": "user1", "role": "admin"})
        t2 = create_token({"sub": "user2", "role": "user"})
        assert t1 != t2
        d1 = decode_token(t1)
        d2 = decode_token(t2)
        assert d1["sub"] == "user1"
        assert d2["sub"] == "user2"
