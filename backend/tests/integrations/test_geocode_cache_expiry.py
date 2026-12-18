import asyncio
import datetime as dt

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import background
from app.config import Settings
from app.db.models import GeocodeCache
from app.domain.models import Coordinate
from app.integrations.geocoding.cache_expiry import delete_expired
from app.integrations.geocoding.google_geocoder import DbGeocodeCache, GoogleGeocoder
from app.main import create_app
from app.services import geocode_cache_service

NOW = dt.datetime(2026, 12, 3, 12, 0, tzinfo=dt.UTC)
DAY = dt.timedelta(days=1)


def _row(key: str, age_days: float, found: bool) -> GeocodeCache:
    return GeocodeCache(
        address_key=key,
        lat=50.0 if found else None,
        lng=30.0 if found else None,
        cached_at=NOW - age_days * DAY,
    )


def _cache(session: Session) -> DbGeocodeCache:
    return DbGeocodeCache(lambda: session, now=lambda: NOW)


@pytest.mark.parametrize(
    ("age_days", "found", "is_fresh"),
    [
        (0, True, True),
        (29.9, True, True),
        (30, True, True),
        (30.1, True, False),
        (365, True, False),
        (0, False, True),
        (6.9, False, True),
        (7, False, True),
        (7.1, False, False),
        (29, False, False),
    ],
)
def test_cache_lookup_respects_ttl(
    session: Session, age_days: float, found: bool, is_fresh: bool
) -> None:
    session.add(_row("a", age_days, found))
    session.flush()
    hit, value = _cache(session).get("a")
    assert hit is is_fresh
    if is_fresh:
        assert value == (Coordinate(50.0, 30.0) if found else None)


def test_put_sets_and_refreshes_cached_at(session: Session) -> None:
    clock = [NOW]
    cache = DbGeocodeCache(lambda: session, now=lambda: clock[0])
    cache.put("a", Coordinate(1, 2))
    assert session.scalar(select(GeocodeCache.cached_at)) == NOW
    clock[0] = NOW + 40 * DAY
    assert cache.get("a") == (False, None)
    cache.put("a", Coordinate(3, 4))
    row = session.execute(select(GeocodeCache.lat, GeocodeCache.cached_at)).one()
    assert (row.lat, row.cached_at) == (3, NOW + 40 * DAY)
    assert cache.get("a") == (True, Coordinate(3, 4))


def test_expired_address_is_requested_from_google_again_and_row_is_updated(
    session: Session,
) -> None:
    key = "вул. хрещатик, 22 | київ"
    session.add(_row(key, 31, found=True))
    session.flush()
    calls: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        body = {"status": "OK", "results": [{"geometry": {"location": {"lat": 50.4, "lng": 30.5}}}]}
        return httpx.Response(200, json=body)

    service = GoogleGeocoder(
        "k", _cache(session), httpx.Client(transport=httpx.MockTransport(handle))
    )
    assert service.geocode("вул. Хрещатик, 22", "Київ") == Coordinate(50.4, 30.5)
    assert len(calls) == 1
    session.expire_all()
    row = session.get(GeocodeCache, key)
    assert (row.lat, row.lng, row.cached_at) == (50.4, 30.5, NOW)
    service.geocode("вул. Хрещатик, 22", "Київ")
    assert len(calls) == 1


def test_cleanup_removes_only_expired_rows(session: Session) -> None:
    session.add_all(
        [
            _row("fresh-found", 1, True),
            _row("found-29", 29, True),
            _row("found-31", 31, True),
            _row("missing-6", 6, False),
            _row("missing-8", 8, False),
            _row("missing-fresh", 0, False),
        ]
    )
    session.flush()
    removed = delete_expired(session, NOW, 30, 7)
    left = set(session.scalars(select(GeocodeCache.address_key)))
    assert removed == 2
    assert left == {"fresh-found", "found-29", "missing-6", "missing-fresh"}


def test_cleanup_does_nothing_on_empty_table(session: Session) -> None:
    assert delete_expired(session, NOW, 30, 7) == 0


def test_settings_have_default_ttl_and_read_env() -> None:
    base = {"database_url": "postgresql+psycopg://x:y@127.0.0.1/z", "jwt_secret": "x" * 20}
    defaults = Settings(**base)
    assert (defaults.geocode_cache_ttl_days, defaults.geocode_cache_not_found_ttl_days) == (30, 7)
    custom = Settings(**base, geocode_cache_ttl_days=10, geocode_cache_not_found_ttl_days=2)
    assert (custom.geocode_cache_ttl_days, custom.geocode_cache_not_found_ttl_days) == (10, 2)


def test_cleanup_service_uses_settings(monkeypatch: pytest.MonkeyPatch, session: Session) -> None:
    now = dt.datetime.now(dt.UTC)
    session.add_all(
        [
            GeocodeCache(address_key="old", lat=1, lng=2, cached_at=now - 31 * DAY),
            GeocodeCache(address_key="new", lat=1, lng=2, cached_at=now - 29 * DAY),
        ]
    )
    session.flush()
    monkeypatch.setattr(geocode_cache_service, "get_session_factory", lambda: lambda: session)
    assert geocode_cache_service.cleanup_geocode_cache() == 1
    assert set(session.scalars(select(GeocodeCache.address_key))) == {"new"}


def test_reset_removes_every_cache_entry(monkeypatch: pytest.MonkeyPatch, session: Session) -> None:
    now = dt.datetime.now(dt.UTC)
    session.add_all(
        [
            GeocodeCache(address_key="old", lat=1, lng=2, cached_at=now - 31 * DAY),
            GeocodeCache(address_key="new", lat=1, lng=2, cached_at=now),
            GeocodeCache(address_key="none", lat=None, lng=None, cached_at=now),
        ]
    )
    session.flush()
    monkeypatch.setattr(geocode_cache_service, "get_session_factory", lambda: lambda: session)
    assert geocode_cache_service.reset_geocode_cache() == 3
    assert list(session.scalars(select(GeocodeCache.address_key))) == []


def test_periodic_job_survives_errors_and_repeats() -> None:
    runs: list[int] = []

    def job() -> None:
        runs.append(1)
        if len(runs) == 1:
            raise RuntimeError("база недоступна")

    async def scenario() -> None:
        task = asyncio.create_task(background.run_periodically(job, 0.01))
        await asyncio.sleep(0.1)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    asyncio.run(scenario())
    assert len(runs) >= 2


def test_server_runs_cleanup_on_startup_and_does_not_crash_on_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[int] = []

    def failing() -> int:
        calls.append(1)
        raise RuntimeError("помилка")

    monkeypatch.setattr(geocode_cache_service, "cleanup_geocode_cache", failing)
    with TestClient(create_app()) as client:
        assert client.get("/openapi.json").status_code == 200
    assert calls == [1]
