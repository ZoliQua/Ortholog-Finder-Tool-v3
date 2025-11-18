"""
API test configuration.

Uses a shared in-memory SQLite database and overrides the FastAPI
dependency so every request hits the same DB with tables already created.
"""

import os

os.environ["OFT_DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["OFT_DEBUG"] = "false"

import asyncio

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from starlette.testclient import TestClient

from app.database import Base, get_db
from app.main import app

# Single engine shared across the entire test session.
# Using StaticPool ensures aiosqlite reuses the same in-memory DB.
from sqlalchemy.pool import StaticPool

_test_engine = create_async_engine(
    "sqlite+aiosqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
_test_session_factory = async_sessionmaker(
    _test_engine, class_=AsyncSession, expire_on_commit=False
)


async def _override_get_db():
    async with _test_session_factory() as session:
        yield session


app.dependency_overrides[get_db] = _override_get_db


@pytest.fixture(scope="session", autouse=True)
def _create_tables():
    """Create all tables once before the test session starts."""
    async def _setup():
        async with _test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.get_event_loop_policy().new_event_loop().run_until_complete(_setup())


@pytest.fixture(scope="session")
def client():
    """Provide a TestClient that reuses the shared in-memory DB."""
    with TestClient(app) as c:
        yield c
