from typing import Any

from webscraper.shared.ports import DatabasePort


class SupabaseAdapter(DatabasePort):
    def __init__(self, url: str, key: str):
        self.url = url
        self.key = key
        self._client = None

    async def _ensure(self):
        if self._client is None:
            from supabase import create_client
            self._client = create_client(self.url, self.key)

    async def save(self, collection: str, data: dict) -> Any:
        await self._ensure()
        resp = self._client.table(collection).insert(data).execute()
        return resp.data

    async def save_many(self, collection: str, data: list[dict]) -> int:
        await self._ensure()
        resp = self._client.table(collection).insert(data).execute()
        return len(resp.data)

    async def query(self, collection: str, filters: dict) -> list[dict]:
        await self._ensure()
        query = self._client.table(collection).select("*")
        for k, v in filters.items():
            query = query.eq(k, v)
        resp = query.execute()
        return resp.data

    async def close(self):
        pass
