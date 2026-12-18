import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.services import geocode_cache_service, matrix_service

logger = logging.getLogger(__name__)

CLEANUP_INTERVAL_SECONDS = 24 * 60 * 60


async def run_periodically(job: Callable[[], object], interval_seconds: float) -> None:
    while True:
        try:
            await asyncio.to_thread(job)
        except Exception:
            logger.exception("Очищення кешу геокодера не вдалося")
        await asyncio.sleep(interval_seconds)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    task = asyncio.create_task(
        run_periodically(
            lambda: geocode_cache_service.cleanup_geocode_cache(), CLEANUP_INTERVAL_SECONDS
        )
    )
    matrix_service.schedule_startup()
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
