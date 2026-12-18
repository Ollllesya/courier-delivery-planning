import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import get_settings
from app.domain.clock import today_in
from app.domain.models import Coordinate
from app.services import matrix_service, path_service
from tests.api.conftest import auth_header, seed_minimal
from tests.api.test_plans import ADDRESSES, add_parcel

PLANS = "/api/v1/plans"
TODAY = today_in(get_settings().timezone)
PATH = [Coordinate(50.45, 30.52), Coordinate(50.451, 30.521), Coordinate(50.45, 30.52)]


@pytest.fixture
def headers(client: TestClient, session: Session) -> dict[str, str]:
    seed_minimal(session)
    response = client.post(
        "/api/v1/auth/login", json={"login": "dispatcher", "password": "dispatcher123"}
    )
    return auth_header(response.json()["accessToken"])


def courier_headers(client: TestClient) -> dict[str, str]:
    token = client.post(
        "/api/v1/auth/login", json={"phone": "+380672145510", "password": "courier123"}
    ).json()["accessToken"]
    return auth_header(token)


def calculate(client: TestClient, headers: dict) -> dict:
    for address in ADDRESSES:
        add_parcel(client, headers, address)
    return client.post(PLANS, json={"date": TODAY.isoformat()}, headers=headers).json()


def test_trips_have_null_path_when_geometry_is_not_ready(client: TestClient, headers: dict) -> None:
    plan = calculate(client, headers)
    trips = [t for r in plan["routes"] for t in r["trips"]]
    assert trips and all(t["path"] is None for t in trips)
    route = client.get("/api/v1/me/route", headers=courier_headers(client)).json()
    assert all(t["path"] is None for t in route["trips"])


def test_path_is_returned_in_plan_and_courier_route_when_ready(
    client: TestClient, headers: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    calculate(client, headers)
    monkeypatch.setattr(
        path_service,
        "paths_for",
        lambda trips, plan_id: {trip.id: PATH for trip in trips},
    )
    plan = client.get(PLANS, params={"date": TODAY.isoformat()}, headers=headers).json()
    for trip in (t for r in plan["routes"] for t in r["trips"]):
        assert trip["path"] == [{"lat": p.lat, "lng": p.lng} for p in PATH]
    route = client.get("/api/v1/me/route", headers=courier_headers(client)).json()
    assert all(t["path"] == [{"lat": p.lat, "lng": p.lng} for p in PATH] for t in route["trips"])
    assert route["trips"][0]["stops"][0]["parcel"]["id"]


def test_saving_a_plan_schedules_its_geometry(
    client: TestClient, headers: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    scheduled: list[int] = []
    monkeypatch.setattr(matrix_service, "schedule_paths", scheduled.append)
    plan = calculate(client, headers)
    assert scheduled == [plan["id"]]
