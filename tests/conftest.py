"""Pytest fixtures: test app with in-memory SQLite and async HTTP client."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.database import Base
from app.dependencies import get_db
from app.api.routes import items, vendors, orders, reports


def _make_test_app(engine) -> FastAPI:
    """Build FastAPI app with test DB engine (lifespan + get_db override)."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        yield
        await engine.dispose()

    app = FastAPI(title="Test Inventory API", lifespan=lifespan)

    session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    async def get_test_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    app.dependency_overrides[get_db] = get_test_db

    app.include_router(items.router, prefix="/api")
    app.include_router(vendors.router, prefix="/api")
    app.include_router(orders.router, prefix="/api")
    app.include_router(reports.router, prefix="/api")

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


@pytest.fixture
async def test_engine():
    """In-memory SQLite engine for tests; disposed after each test."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        future=True,
    )
    yield engine
    await engine.dispose()


@pytest.fixture
async def app(test_engine):
    """FastAPI app using test engine; fresh DB per test. Tables created before first request."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield _make_test_app(test_engine)


@pytest.fixture
async def client(app: FastAPI):
    """Async HTTP client for the test app."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac


@pytest.fixture
async def db_session(test_engine):
    """Async DB session for unit testing CRUD; tables created, session committed on close."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# Role headers for permission tests
OWNER_HEADERS = {"X-User-Role": "Owner"}
PURCHASING_HEADERS = {"X-User-Role": "Purchasing"}
WAREHOUSE_HEADERS = {"X-User-Role": "Warehouse"}
SALES_CLERK_HEADERS = {"X-User-Role": "SalesClerk"}
