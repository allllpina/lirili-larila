"""Async SQLAlchemy engine and the FastAPI session dependency."""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings

settings = get_settings()

DATABASE_URL = (
    f"postgresql+asyncpg://{settings.postgres_user.get_secret_value()}:"
    f"{settings.postgres_password.get_secret_value()}@"
    f"{settings.postgres_host}:{settings.postgres_port}/"
    f"{settings.postgres_db.get_secret_value()}"
)

# TODO(roadmap 0.3): make echo configurable via env.
engine = create_async_engine(DATABASE_URL, echo=True)

AsyncSessionLocal = sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
