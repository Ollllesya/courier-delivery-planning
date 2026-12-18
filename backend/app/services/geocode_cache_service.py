import datetime as dt
import logging

from sqlalchemy import delete

from app.config import get_settings
from app.db.models.geocode_cache import GeocodeCache
from app.db.session import get_session_factory
from app.integrations.geocoding.cache_expiry import delete_expired

logger = logging.getLogger(__name__)


def reset_geocode_cache() -> int:
    with get_session_factory()() as db:
        removed: int = db.execute(delete(GeocodeCache)).rowcount
        db.commit()
    logger.info("Кеш геокодера повністю скинуто: видалено записів — %d", removed)
    return removed


def cleanup_geocode_cache() -> int:
    settings = get_settings()
    with get_session_factory()() as db:
        removed = delete_expired(
            db,
            dt.datetime.now(dt.UTC),
            settings.geocode_cache_ttl_days,
            settings.geocode_cache_not_found_ttl_days,
        )
    logger.info("Кеш геокодера: видалено прострочених записів — %d", removed)
    return removed
