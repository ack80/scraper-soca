from webscraper.shared.auth.user_context import UserContext, authenticate, _load_static_users


class TestUserContext:
    def test_defaults(self):
        ctx = UserContext()
        assert ctx.user_id == ""
        assert ctx.role == "guest"
        assert ctx.permissions == []

    def test_has_permission(self):
        ctx = UserContext(permissions=["read", "write"])
        assert ctx.has_permission("read") is True
        assert ctx.has_permission("delete") is False

    def test_is_admin(self):
        assert UserContext(role="admin").is_admin() is True
        assert UserContext(role="user").is_admin() is False
        assert UserContext(role="guest").is_admin() is False

    def test_authenticate_admin(self):
        ctx = authenticate("admin", "admin")
        assert ctx is not None
        assert ctx.user_id == "admin"
        assert ctx.role == "admin"
        assert "admin" in ctx.permissions

    def test_authenticate_user(self):
        ctx = authenticate("user", "user")
        assert ctx is not None
        assert ctx.user_id == "user"
        assert ctx.role == "user"
        assert "read" in ctx.permissions

    def test_authenticate_wrong_password(self):
        ctx = authenticate("admin", "wrong")
        assert ctx is None

    def test_authenticate_unknown_user(self):
        ctx = authenticate("nonexistent", "pass")
        assert ctx is None

    def test_static_users_defaults(self):
        users = _load_static_users()
        assert "admin" in users
        assert "user" in users
        assert users["admin"]["role"] == "admin"
        assert users["user"]["role"] == "user"
