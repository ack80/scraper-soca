from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class ScraperResult:
    source: str
    data: list[dict]
    files: list[str]
    raw: Any


class DatabasePort(ABC):
    @abstractmethod
    async def save(self, collection: str, data: dict) -> Any: ...

    @abstractmethod
    async def save_many(self, collection: str, data: list[dict]) -> int: ...

    @abstractmethod
    async def query(self, collection: str, filters: dict) -> list[dict]: ...

    @abstractmethod
    async def close(self): ...


class NotifierPort(ABC):
    @abstractmethod
    async def send(self, to: str, subject: str, body: str) -> bool: ...


class AuthPort(ABC):
    @abstractmethod
    async def login(self, page, creds: dict) -> bool: ...

    @abstractmethod
    async def is_authenticated(self, page) -> bool: ...


class BrowserPort(ABC):
    @abstractmethod
    async def page(self) -> Any: ...

    @abstractmethod
    async def close(self): ...

    async def context(self) -> Any | None:
        return None
