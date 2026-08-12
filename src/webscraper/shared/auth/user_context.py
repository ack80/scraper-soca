import json
import os
from dataclasses import dataclass, field
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from webscraper.shared.auth.jwt import decode_token

security = HTTPBearer(auto_error=False)


@dataclass
class UserContext:
    user_id: str = ""
    role: str = "guest"
    permissions: list[str] = field(default_factory=list)

    def has_permission(self, perm: str) -> bool:
        return perm in self.permissions

    def is_admin(self) -> bool:
        return self.role == "admin"


_STATIC_USERS: dict[str, dict] | None = None


def _load_static_users() -> dict[str, dict]:
    global _STATIC_USERS
    if _STATIC_USERS is not None:
        return _STATIC_USERS

    raw = os.getenv("STATIC_USERS", "")
    if raw:
        try:
            _STATIC_USERS = json.loads(raw)
            return _STATIC_USERS
        except json.JSONDecodeError:
            pass

    _STATIC_USERS = {
        "admin": {
            "password": os.getenv("ADMIN_PASSWORD", "admin"),
            "role": "admin",
            "permissions": ["read", "write", "delete", "admin"],
        },
        "user": {
            "password": os.getenv("USER_PASSWORD", "user"),
            "role": "user",
            "permissions": ["read", "write"],
        },
    }
    return _STATIC_USERS


def authenticate(username: str, password: str) -> UserContext | None:
    users = _load_static_users()
    entry = users.get(username)
    if entry and entry["password"] == password:
        return UserContext(
            user_id=username,
            role=entry["role"],
            permissions=entry.get("permissions", []),
        )
    return None


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)] = None,
    request: Request | None = None,
) -> UserContext:
    if request and hasattr(request.state, "user"):
        return request.state.user

    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    payload = decode_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    return UserContext(
        user_id=payload.get("sub", ""),
        role=payload.get("role", "guest"),
        permissions=payload.get("permissions", []),
    )


CurrentUser = Annotated[UserContext, Depends(get_current_user)]
