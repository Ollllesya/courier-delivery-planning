import datetime as dt

from sqlalchemy import and_, delete, or_
from sqlalchemy.orm import Session

from app.db.models.geocode_cache import GeocodeCache


def is_expired(row: GeocodeCache, now: dt.datetime, ttl_days: int, not_found_ttl_days: int) -> bool:
    found = row.lat is not None and row.lng is not None
    return now - row.cached_at > dt.timedelta(days=ttl_days if found else not_found_ttl_days)


def delete_expired(db: Session, now: dt.datetime, ttl_days: int, not_found_ttl_days: int) -> int:
    found_limit = now - dt.timedelta(days=ttl_days)
    not_found_limit = now - dt.timedelta(days=not_found_ttl_days)
    expired = or_(
        and_(GeocodeCache.lat.is_not(None), GeocodeCache.cached_at < found_limit),
        and_(GeocodeCache.lat.is_(None), GeocodeCache.cached_at < not_found_limit),
    )
    result = db.execute(delete(GeocodeCache).where(expired))
    db.commit()
    return result.rowcount
