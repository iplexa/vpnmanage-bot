from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from datetime import datetime, timedelta, date

from config import DB_DSN


class Database:
    def __init__(self, dsn: str = DB_DSN, echo: bool = True):
        self.engine = create_async_engine(dsn, echo=echo, future=True)
        self.AsyncSessionLocal = sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        async with self.AsyncSessionLocal() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    