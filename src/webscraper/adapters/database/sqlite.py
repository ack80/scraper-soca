from typing import Any

from webscraper.shared.ports import DatabasePort


class SQLiteAdapter(DatabasePort):
    def __init__(self, db_url: str):
        from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

        from webscraper.shared.models import Base

        self.engine = create_async_engine(db_url.replace("sqlite://", "sqlite+aiosqlite://"))
        self.session_factory = async_sessionmaker(self.engine, expire_on_commit=False)
        self.Base = Base

    async def init(self):
        async with self.engine.begin() as conn:
            await conn.run_sync(self.Base.metadata.create_all)

    async def save(self, collection: str, data: dict) -> Any:
        from webscraper.shared.models import ScraperJob, ScraperResult
        model_map = {"results": ScraperResult, "jobs": ScraperJob}
        model_cls = model_map.get(collection)
        if not model_cls:
            return None
        async with self.session_factory() as session:
            obj = model_cls(**data)
            session.add(obj)
            await session.commit()
            return obj

    async def save_many(self, collection: str, data: list[dict]) -> int:
        count = 0
        for item in data:
            await self.save(collection, item)
            count += 1
        return count

    async def query(self, collection: str, filters: dict) -> list[dict]:
        from webscraper.shared.models import ScraperJob, ScraperResult
        model_map = {"results": ScraperResult, "jobs": ScraperJob}
        model_cls = model_map.get(collection)
        if not model_cls:
            return []
        async with self.session_factory() as session:
            from sqlalchemy import select
            stmt = select(model_cls)
            for k, v in filters.items():
                if hasattr(model_cls, k):
                    stmt = stmt.where(getattr(model_cls, k) == v)
            result = await session.execute(stmt)
            rows = result.scalars().all()
            return [{c.name: getattr(r, c.name) for c in model_cls.__table__.columns} for r in rows]

    async def close(self):
        await self.engine.dispose()
