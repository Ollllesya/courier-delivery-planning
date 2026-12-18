import datetime as dt
import logging

import httpx
import pytest
from sqlalchemy.orm import Session

from app.domain.errors import ConflictError
from app.domain.models import Coordinate
from app.integrations.geocoding.base import GeocodingUnavailable, lookup
from app.integrations.geocoding.google_geocoder import (
    DailyBudget,
    DbGeocodeCache,
    GoogleGeocoder,
    bounds_around,
)

POINT = Coordinate(50.45, 30.52)


class MemoryCache:
    def __init__(self) -> None:
        self.data: dict[str, Coordinate | None] = {}

    def get(self, key: str) -> tuple[bool, Coordinate | None]:
        return key in self.data, self.data.get(key)

    def put(self, key: str, value: Coordinate | None) -> None:
        self.data[key] = value


def geocoder(handler: httpx.MockTransport, cache: MemoryCache | None = None) -> GoogleGeocoder:
    return GoogleGeocoder("test-key", cache or MemoryCache(), httpx.Client(transport=handler))


def test_geocoder_returns_coordinate_and_caches_it() -> None:
    calls: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json=ok_body())

    service = geocoder(httpx.MockTransport(handle))
    assert service.geocode("вул. Хрещатик, 22", "Київ") == Coordinate(50.4, 30.5)
    assert service.geocode("вул. Хрещатик, 22", "Київ") == Coordinate(50.4, 30.5)
    assert len(calls) == 1
    assert calls[0].url.params["key"] == "test-key"
    assert calls[0].url.params["components"] == "country:UA"


def test_db_cache_roundtrip(session: Session) -> None:
    cache = DbGeocodeCache(lambda: session)
    assert cache.get("a") == (False, None)
    cache.put("a", Coordinate(1.5, 2.5))
    cache.put("b", None)
    assert cache.get("a") == (True, Coordinate(1.5, 2.5))
    assert cache.get("b") == (True, None)


def test_geocoder_factory_refuses_google_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import get_settings
    from app.integrations.geocoding.factory import get_geocoder

    settings = get_settings()
    monkeypatch.setattr(settings, "geocoder", "google")
    monkeypatch.setattr(settings, "google_maps_api_key", None)
    get_geocoder.cache_clear()
    with pytest.raises(ConflictError) as geo:
        get_geocoder()
    assert geo.value.code == "googleNotConfigured"
    get_geocoder.cache_clear()


KEY = "дуже-секретний-ключ-test"


def ok_body(
    location_type: str = "ROOFTOP",
    partial: bool = False,
    types: tuple[str, ...] = ("street_address",),
    street_number: bool = True,
    lat: float = 50.4,
    lng: float = 30.5,
) -> dict:
    components = [{"types": ["route"]}]
    if street_number:
        components.append({"types": ["street_number"]})
    result: dict = {
        "types": list(types),
        "address_components": components,
        "geometry": {"location": {"lat": lat, "lng": lng}, "location_type": location_type},
    }
    if partial:
        result["partial_match"] = True
    return {"status": "OK", "results": [result]}


def google(body: dict | Exception | None = None, status: int = 200, **kwargs) -> tuple:
    calls: list[httpx.Request] = []
    cache = kwargs.pop("cache", MemoryCache())

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if isinstance(body, Exception):
            raise body
        return httpx.Response(status, json=body if body is not None else ok_body())

    client = httpx.Client(transport=httpx.MockTransport(handle))
    return GoogleGeocoder(KEY, cache, client, **kwargs), calls, cache


def test_request_has_language_region_components_and_bounds_around_the_depot() -> None:
    bounds = bounds_around(50.4501, 30.5234)
    service, calls, _ = google(bounds_provider=lambda: bounds)
    service.geocode("вул. Хрещатик, 22", "Київ")
    params = calls[0].url.params
    assert (params["language"], params["region"], params["components"]) == (
        "uk",
        "ua",
        "country:UA",
    )
    assert params["address"] == "вул. Хрещатик, 22, Київ"
    assert params["bounds"] == bounds


def test_bounds_are_plus_minus_15_km() -> None:
    south_west, north_east = bounds_around(50.4501, 30.5234).split("|")
    lat1, lng1 = map(float, south_west.split(","))
    lat2, lng2 = map(float, north_east.split(","))
    assert (lat2 - lat1) * 111.195 == pytest.approx(30.0, abs=0.01)
    assert (lng2 - lng1) * 111.195 * 0.6358 == pytest.approx(30.0, rel=0.01)
    assert lat1 < 50.4501 < lat2 and lng1 < 30.5234 < lng2


def test_bounds_are_not_sent_for_the_depot_address_or_without_a_depot() -> None:
    service, calls, _ = google(bounds_provider=lambda: bounds_around(50.45, 30.52))
    service.geocode_detailed("вул. Хрещатик, 1", "Київ", bounded=False)
    assert "bounds" not in calls[0].url.params
    nowhere, calls2, _ = google(bounds_provider=lambda: None)
    nowhere.geocode("вул. Хрещатик, 2", "Київ")
    assert "bounds" not in calls2[0].url.params


@pytest.mark.parametrize(
    ("location_type", "partial", "approximate"),
    [
        ("ROOFTOP", False, False),
        ("RANGE_INTERPOLATED", False, False),
        ("GEOMETRIC_CENTER", False, False),
        ("APPROXIMATE", False, True),
        ("ROOFTOP", True, False),
    ],
)
def test_imprecise_results_keep_coordinates_but_are_flagged(
    location_type: str, partial: bool, approximate: bool
) -> None:
    service, _, cache = google(ok_body(location_type, partial))
    result = service.geocode_detailed("вул. Хрещатик", "Київ")
    assert result.coordinate == Coordinate(50.4, 30.5)
    assert result.approximate is approximate
    assert list(cache.data.values()) == [Coordinate(50.4, 30.5)]
    again = service.geocode_detailed("вул. Хрещатик", "Київ")
    assert again.approximate is approximate


def test_zero_results_means_not_recognized_and_is_cached() -> None:
    service, calls, cache = google({"status": "ZERO_RESULTS", "results": []})
    assert service.geocode("вул. Вигадана, 1", "Київ") is None
    assert service.geocode("вул. Вигадана, 1", "Київ") is None
    assert len(calls) == 1
    assert list(cache.data.values()) == [None]


@pytest.mark.parametrize(
    "body",
    [
        {"status": "OVER_QUERY_LIMIT", "results": []},
        {"status": "REQUEST_DENIED", "results": [], "error_message": "The provided API key"},
        {"status": "INVALID_REQUEST", "results": []},
        {"status": "UNKNOWN_ERROR", "results": []},
    ],
)
def test_error_statuses_raise_a_clear_error_and_are_not_cached(body: dict) -> None:
    service, calls, cache = google(body)
    with pytest.raises(GeocodingUnavailable) as error:
        service.geocode("вул. Хрещатик, 22", "Київ")
    assert error.value.message and KEY not in error.value.message
    assert cache.data == {}
    with pytest.raises(GeocodingUnavailable):
        service.geocode("вул. Хрещатик, 22", "Київ")
    assert len(calls) == 2


@pytest.mark.parametrize(
    "failure",
    [httpx.ConnectTimeout("timeout"), httpx.ConnectError("немає мережі")],
)
def test_timeouts_and_network_errors_are_not_cached(failure: Exception) -> None:
    service, _, cache = google(failure)
    with pytest.raises(GeocodingUnavailable):
        service.geocode("вул. Хрещатик, 22", "Київ")
    assert cache.data == {}


def test_http_error_status_is_not_cached() -> None:
    service, _, cache = google({"error": "x"}, status=503)
    with pytest.raises(GeocodingUnavailable, match="HTTP 503"):
        service.geocode("вул. Хрещатик, 22", "Київ")
    assert cache.data == {}


def test_key_never_reaches_the_log_or_the_error(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger="app")
    for failure in (
        httpx.ConnectTimeout(f"https://x?key={KEY}"),
        {"status": "REQUEST_DENIED", "results": []},
    ):
        service, _, _ = google(failure)
        with pytest.raises(GeocodingUnavailable) as error:
            service.geocode("вул. Хрещатик, 22", "Київ")
        assert KEY not in error.value.message
    assert KEY not in caplog.text
    assert "REQUEST_DENIED" in caplog.text


def test_daily_limit_blocks_requests_but_cached_addresses_do_not_count() -> None:
    day = [dt.date(2026, 12, 3)]
    budget = DailyBudget(2, lambda: day[0])
    service, calls, _ = google(budget=budget)
    service.geocode("вул. А, 1", "Київ")
    service.geocode("вул. А, 1", "Київ")
    service.geocode("вул. Б, 2", "Київ")
    assert (len(calls), budget.used) == (2, 2)
    with pytest.raises(GeocodingUnavailable) as error:
        service.geocode("вул. В, 3", "Київ")
    assert error.value.message == "Перевищено денний ліміт геокодування"
    assert error.value.code == "geocodeDailyLimit"
    assert len(calls) == 2
    service.geocode("вул. А, 1", "Київ")
    day[0] = dt.date(2026, 12, 4)
    service.geocode("вул. В, 3", "Київ")
    assert (len(calls), budget.used) == (3, 1)


def test_lookup_of_a_geocoder_without_details_is_precise() -> None:
    class Plain:
        def geocode(self, address: str, city: str) -> Coordinate | None:
            return POINT

    result = lookup(Plain(), "вул. Хрещатик, 22", "Київ")
    assert (result.coordinate, result.approximate) == (POINT, False)


def test_seed_never_calls_the_geocoder(monkeypatch: pytest.MonkeyPatch, session: Session) -> None:
    from app.integrations.geocoding import factory
    from app.seed.seed import run_seed

    def boom() -> None:
        raise AssertionError("seed не повинен геокодувати")

    monkeypatch.setattr(factory, "get_geocoder", boom)
    run_seed(session)


DEPOT = Coordinate(50.4501, 30.5234)


def classify(body: dict, **kwargs):
    service, _, cache = google(body, depot_provider=lambda: DEPOT, **kwargs)
    return service.geocode_detailed("вул. Тест, 1", "Київ"), service, cache


@pytest.mark.parametrize("types", [("locality", "political"), ("administrative_area_level_1",)])
def test_only_city_or_region_result_is_not_recognized_and_cached_as_not_found(
    types: tuple[str, ...],
) -> None:
    result, _, cache = classify(ok_body(types=types, street_number=False))
    assert result.coordinate is None
    assert (result.approximate, result.imprecise) == (False, False)
    assert list(cache.data.values()) == [None]


def test_invented_street_found_only_as_a_city_is_not_recognized() -> None:
    result, _, _ = classify(ok_body("APPROXIMATE", types=("locality", "political")))
    assert result.coordinate is None


def test_route_only_is_approximate_but_keeps_coordinates() -> None:
    result, _, _ = classify(ok_body("GEOMETRIC_CENTER", types=("route",), street_number=False))
    assert result.coordinate == Coordinate(50.4, 30.5)
    assert result.approximate is True


def test_partial_match_without_street_number_is_approximate() -> None:
    result, _, _ = classify(ok_body("ROOFTOP", partial=True, street_number=False))
    assert result.approximate is True and result.coordinate is not None


@pytest.mark.parametrize("types", [("street_address",), ("premise",), ("subpremise",)])
def test_building_with_number_is_precise_even_for_geometric_center(types: tuple[str, ...]) -> None:
    result, _, _ = classify(ok_body("GEOMETRIC_CENTER", types=types))
    assert result.coordinate is not None
    assert (result.approximate, result.imprecise) == (False, False)


def test_approximate_without_street_number_is_too_imprecise_and_has_no_coordinates() -> None:
    result, service, cache = classify(ok_body("APPROXIMATE", types=("route",), street_number=False))
    assert result.coordinate is None and result.imprecise is True
    assert list(cache.data.values()) == [None]
    again = service.geocode_detailed("вул. Тест, 1", "Київ")
    assert again.coordinate is None and again.imprecise is True


def test_result_farther_than_15_km_from_the_depot_is_too_imprecise() -> None:
    result, _, cache = classify(ok_body(lat=50.8, lng=30.9))
    assert result.coordinate is None and result.imprecise is True
    assert list(cache.data.values()) == [None]


def test_distance_limit_is_configurable_and_not_applied_to_the_depot_address() -> None:
    near_edge = ok_body(lat=50.4501 + 20 / 111.195)
    far, _, _ = classify(near_edge)
    assert far.coordinate is None
    allowed, _, _ = classify(near_edge, max_distance_km=25.0)
    assert allowed.coordinate is not None
    service, _, _ = google(near_edge, depot_provider=lambda: DEPOT)
    assert service.geocode_detailed("вул. Центр, 1", "Київ", bounded=False).coordinate is not None
