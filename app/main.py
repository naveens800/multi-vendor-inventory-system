"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.database import engine, Base
from app.logging_config import configure_logging, get_logger
from app.middleware.logging_middleware import TraceIdAndLoggingMiddleware
from app.api.routes import items, vendors, orders, reports

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create DB tables on startup (for dev; use migrations in production)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("application_started", event="lifespan_ready")
    yield
    await engine.dispose()
    logger.info("application_stopped", event="lifespan_shutdown")


def create_application() -> FastAPI:
    """Application factory."""
    settings = get_settings()
    configure_logging(log_level=settings.log_level, log_file=settings.log_file)

    app = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        lifespan=lifespan,
    )
    app.add_middleware(TraceIdAndLoggingMiddleware)
    app.include_router(items.router, prefix="/api", tags=[])
    app.include_router(vendors.router, prefix="/api")
    app.include_router(orders.router, prefix="/api")
    app.include_router(reports.router, prefix="/api")
    return app


app = create_application()


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check."""
    return {"status": "ok"}
