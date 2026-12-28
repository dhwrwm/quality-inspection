import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import Settings
from app.db.session import create_engine, create_session_factory, get_engine
from app.modules.dashboard.router import router as dashboard_router
from app.modules.inspections.router import router as inspections_router

logger = logging.getLogger(__name__)

READINESS_TIMEOUT_SECONDS = 3


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = Settings()
    engine = create_engine(settings.database_url)
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(title="Quality Inspection API", lifespan=lifespan)
app.include_router(inspections_router)
app.include_router(dashboard_router)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    """Report what is wrong without echoing the input.

    FastAPI's default response repeats the input, and fails with a 500 when the input cannot be
    written as JSON, such as NaN.
    """
    detail = [{key: item[key] for key in ("type", "loc", "msg")} for item in error.errors()]
    return JSONResponse({"detail": detail}, status.HTTP_422_UNPROCESSABLE_CONTENT)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness: the process is serving requests. Deliberately ignores dependencies."""
    return {"status": "ok"}


@app.get("/health/ready")
async def ready(engine: Annotated[AsyncEngine, Depends(get_engine)]) -> dict[str, str]:
    """Readiness: the API can reach PostgreSQL."""
    try:
        async with asyncio.timeout(READINESS_TIMEOUT_SECONDS), engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception as error:  # Any failure, whatever its type, means "not ready".
        logger.warning("Database readiness check failed", exc_info=True)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database unavailable"
        ) from error
    return {"status": "ready"}
