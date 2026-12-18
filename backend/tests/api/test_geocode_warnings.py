import datetime as dt

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Depot, Parcel
from app.domain.clock import today_in
from app.domain.models import Coordinate
from app.integrations.geocoding.base import GeocodeResult, GeocodingUnavailable
from app.integrations.geocoding.factory import get_geocoder
from tests.api.conftest import auth_header, seed_minimal
from tests.api.test_import import upload
from tests.integrations.test_excel import make_xlsx

PARCELS = "/api/v1/parcels"
DEPOT = "/api/v1/depot"
TODAY = today_in(get_settings().timezone)
APPROXIMATE = "Адресу знайдено неточно — перевірте"
NOT_FOUND = "Адресу не знайдено — посилку додано без координат, у план не ввійде"
IMPRECISE = "Адресу не вдалося визначити точно — виправте адресу (вкажіть вулицю й номер будинку)"


class StubGeocoder:

    def __init__(self) -> None:
        self.calls: list[tuple[str, bool]] = []

    def geocode(self, address: str, city: str) -> Coordinate | None:
        return self.geocode_detailed(address, city).coordinate

    def geocode_detailed(self, address: str, city: str, bounded: bool = True) -> GeocodeResult:
        self.calls.append((address, bounded))
        if "Збій" in address:
            raise GeocodingUnavailable(
                "Перевищено денний ліміт геокодування", code="geocodeDailyLimit"
            )
        if "Вигадана" in address:
            return GeocodeResult(None)
        if "Далека" in address:
            return GeocodeResult(None, imprecise=True)
        point = Coordinate(50.45, 30.52)
        return GeocodeResult(point, approximate="Неточна" in address)


@pytest.fixture
def stub(app: FastAPI) -> StubGeocoder:
    geocoder = StubGeocoder()
    app.dependency_overrides[get_geocoder] = lambda: geocoder
    return geocoder


@pytest.fixture
def headers(client: TestClient, session: Session) -> dict[str, str]:
    seed_minimal(session)
    response = client.post(
        "/api/v1/auth/login", json={"login": "dispatcher", "password": "dispatcher123"}
    )
    return auth_header(response.json()["accessToken"])


def body(address: str) -> dict:
    return {
        "date": TODAY.isoformat(),
        "address": address,
        "weightKg": 1.0,
        "dimensionsCm": {"length": 20, "width": 20, "height": 10},
    }


def test_precise_parcel_has_no_warnings(
    client: TestClient, headers: dict, stub: StubGeocoder
) -> None:
    response = client.post(PARCELS, json=body("вул. Хрещатик, 22"), headers=headers)
    assert response.status_code == 201
    assert response.json()["warnings"] == []
    assert response.json()["coordinate"] is not None


def test_approximate_parcel_is_added_with_a_warning(
    client: TestClient, headers: dict, stub: StubGeocoder, session: Session
) -> None:
    response = client.post(PARCELS, json=body("вул. Неточна"), headers=headers)
    assert response.status_code == 201
    assert response.json()["warnings"] == [APPROXIMATE]
    assert response.json()["coordinate"] == {"lat": 50.45, "lng": 30.52}
    assert session.scalars(select(Parcel)).one().lat == 50.45


def test_editing_the_address_returns_the_warning_and_other_edits_do_not(
    client: TestClient, headers: dict, stub: StubGeocoder
) -> None:
    created = client.post(PARCELS, json=body("вул. Хрещатик, 22"), headers=headers).json()
    url = f"{PARCELS}/{created['id']}"
    edited = client.patch(url, json={"address": "вул. Неточна"}, headers=headers).json()
    assert edited["warnings"] == [APPROXIMATE]
    assert client.patch(url, json={"priority": "high"}, headers=headers).json()["warnings"] == []


def test_unavailable_geocoder_leaves_the_parcel_without_coordinates(
    client: TestClient, headers: dict, stub: StubGeocoder, session: Session
) -> None:
    response = client.post(PARCELS, json=body("вул. Збій, 1"), headers=headers)
    assert response.status_code == 201
    assert response.json()["coordinate"] is None
    assert response.json()["warnings"] == [
        "Не вдалося визначити координати: Перевищено денний ліміт геокодування"
    ]
    assert session.scalars(select(Parcel)).one().lat is None


def test_unrecognized_address_is_added_without_coordinates_with_a_warning(
    client: TestClient, headers: dict, stub: StubGeocoder
) -> None:
    response = client.post(PARCELS, json=body("вул. Вигадана, 7"), headers=headers)
    assert response.status_code == 201
    assert response.json()["coordinate"] is None
    assert response.json()["warnings"] == [NOT_FOUND]


def test_too_imprecise_address_has_no_coordinates_and_asks_to_fix_it(
    client: TestClient, headers: dict, stub: StubGeocoder, session: Session
) -> None:
    response = client.post(PARCELS, json=body("вул. Далека, 5"), headers=headers)
    assert response.json()["coordinate"] is None
    assert response.json()["warnings"] == [IMPRECISE]
    assert session.scalars(select(Parcel)).one().lat is None


def test_fixing_the_address_geocodes_it_again(
    client: TestClient, headers: dict, stub: StubGeocoder
) -> None:
    created = client.post(PARCELS, json=body("вул. Далека, 5"), headers=headers).json()
    fixed = client.patch(
        f"{PARCELS}/{created['id']}", json={"address": "вул. Хрещатик, 22"}, headers=headers
    ).json()
    assert fixed["coordinate"] == {"lat": 50.45, "lng": 30.52}
    assert fixed["warnings"] == []


def test_import_reports_approximate_rows_separately_from_errors(
    client: TestClient, headers: dict, stub: StubGeocoder
) -> None:
    content = make_xlsx(
        [
            ["вул. Хрещатик, 22", 1, 20, 20, 10, None],
            ["вул. Неточна", 1, 20, 20, 10, None],
            ["вул. Лаврська, 15", "багато", 20, 20, 10, None],
            ["вул. Неточна 2", 1, 20, 20, 10, None],
            ["вул. Вигадана, 7", 1, 20, 20, 10, None],
            ["вул. Далека, 5", 1, 20, 20, 10, None],
        ]
    )
    result = upload(client, headers, content).json()
    assert result["imported"] == 5
    assert [e["row"] for e in result["errors"]] == [4]
    assert [(w["row"], w["code"], w["message"]) for w in result["warnings"]] == [
        (3, "addressApproximate", APPROXIMATE),
        (5, "addressApproximate", APPROXIMATE),
        (6, "addressNotFound", NOT_FOUND),
        (7, "addressNotFound", IMPRECISE),
    ]


def test_import_stops_calling_the_geocoder_after_the_first_failure(
    client: TestClient, headers: dict, stub: StubGeocoder
) -> None:
    content = make_xlsx([[f"вул. Збій {i}", 1, 20, 20, 10, None] for i in range(5)])
    result = upload(client, headers, content).json()
    assert result["imported"] == 5
    assert len(result["warnings"]) == 5
    assert {w["code"] for w in result["warnings"]} == {"geocodingUnavailable"}
    assert len(stub.calls) == 1


def test_depot_address_is_geocoded_without_bounds(
    client: TestClient, headers: dict, stub: StubGeocoder, session: Session
) -> None:
    response = client.put(
        DEPOT, json={"name": "Центр 2", "address": "вул. Хрещатик, 1"}, headers=headers
    )
    assert response.status_code == 200
    assert stub.calls == [("вул. Хрещатик, 1", False)]
    assert len(list(session.scalars(select(Depot)))) == 2


def test_depot_with_unavailable_geocoder_is_409_and_unchanged(
    client: TestClient, headers: dict, stub: StubGeocoder, session: Session
) -> None:
    response = client.put(
        DEPOT, json={"name": "Центр 2", "address": "вул. Збій, 1"}, headers=headers
    )
    assert response.status_code == 409
    assert response.json()["code"] == "geocodeDailyLimit"
    assert len(list(session.scalars(select(Depot)))) == 1


def test_parcel_response_is_still_valid_in_the_list(
    client: TestClient, headers: dict, stub: StubGeocoder
) -> None:
    client.post(PARCELS, json=body("вул. Неточна"), headers=headers)
    listed = client.get(PARCELS, params={"date": dt.date.today().isoformat()}, headers=headers)
    assert listed.status_code == 200
