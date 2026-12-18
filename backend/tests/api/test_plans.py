import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Depot, Parcel, Trip, TripStop
from app.domain.clock import today_in
from tests.api.conftest import auth_header, seed_minimal

PLANS = "/api/v1/plans"
TODAY = today_in(get_settings().timezone)
TOMORROW = TODAY + dt.timedelta(days=1)
ADDRESSES = ["вул. Хрещатик, 22", "вул. Володимирська, 10", "вул. Саксаганського, 41"]


@pytest.fixture
def headers(client: TestClient, session: Session) -> dict[str, str]:
    seed_minimal(session)
    response = client.post(
        "/api/v1/auth/login", json={"login": "dispatcher", "password": "dispatcher123"}
    )
    return auth_header(response.json()["accessToken"])


def add_parcel(client: TestClient, headers: dict, address: str, date: dt.date = TODAY) -> str:
    response = client.post(
        "/api/v1/parcels",
        headers=headers,
        json={
            "date": date.isoformat(),
            "address": address,
            "weightKg": 1.0,
            "dimensionsCm": {"length": 20, "width": 20, "height": 10},
        },
    )
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def calculate(client: TestClient, headers: dict, date: dt.date = TODAY):
    return client.post(PLANS, json={"date": date.isoformat()}, headers=headers)


def test_calculate_returns_plan_in_contract_format(client: TestClient, headers: dict) -> None:
    ids = [add_parcel(client, headers, a) for a in ADDRESSES]
    response = calculate(client, headers)
    assert response.status_code == 200, response.text
    plan = response.json()
    assert plan["date"] == TODAY.isoformat()
    assert plan["algorithm"] == "alns-v1"
    assert plan["depot"]["coordinate"]["lat"] == pytest.approx(50.4501)
    assert plan["availableCount"] == 1
    assert plan["shortage"] is None
    assert plan["totalTripMinutes"] > 0
    route = plan["routes"][0]
    assert route["trips"][0]["start"] == "09:00"
    assert len(route["finishTime"]) == 5
    in_plan = {s["parcelId"] for t in route["trips"] for s in t["stops"]}
    assert in_plan | {u["parcelId"] for u in plan["unassigned"]} == set(ids)


def test_calculate_marks_parcels_assigned_and_get_returns_same_plan(
    client: TestClient, headers: dict
) -> None:
    add_parcel(client, headers, ADDRESSES[0])
    created = calculate(client, headers).json()
    fetched = client.get(PLANS, params={"date": TODAY.isoformat()}, headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["id"] == created["id"]
    parcels = client.get("/api/v1/parcels", params={"date": TODAY.isoformat()}, headers=headers)
    assert [p["status"] for p in parcels.json()] == ["assigned"]


def test_get_plan_without_calculation_is_404(client: TestClient, headers: dict) -> None:
    response = client.get(PLANS, params={"date": TODAY.isoformat()}, headers=headers)
    assert response.status_code == 404
    assert response.json()["code"] == "planNotFound"


def test_recalculation_replaces_plan_and_keeps_one_plan_per_date(
    client: TestClient, headers: dict
) -> None:
    add_parcel(client, headers, ADDRESSES[0])
    first = calculate(client, headers).json()
    add_parcel(client, headers, ADDRESSES[1])
    second = calculate(client, headers).json()
    assert second["id"] != first["id"]
    stops = [s for r in second["routes"] for t in r["trips"] for s in t["stops"]]
    assert len(stops) == 2


def test_recalculation_forbidden_when_plan_in_progress(
    client: TestClient, headers: dict, session: Session
) -> None:
    parcel_id = add_parcel(client, headers, ADDRESSES[0])
    calculate(client, headers)
    parcel = session.get(Parcel, parcel_id)
    assert parcel is not None
    parcel.status = "delivered"
    session.flush()
    response = calculate(client, headers)
    assert response.status_code == 409
    assert response.json()["code"] == "planInProgress"


def test_calculation_for_past_date_is_conflict(client: TestClient, headers: dict) -> None:
    yesterday = TODAY - dt.timedelta(days=1)
    add_parcel(client, headers, ADDRESSES[0], yesterday)
    response = calculate(client, headers, yesterday)
    assert response.status_code == 409
    assert response.json()["code"] == "planDateInPast"


def test_calculation_without_parcels_or_couriers_is_conflict(
    client: TestClient, headers: dict
) -> None:
    assert calculate(client, headers).json()["code"] == "noParcels"
    add_parcel(client, headers, ADDRESSES[0], TOMORROW)
    response = calculate(client, headers, TOMORROW)
    assert response.status_code == 409
    assert response.json()["code"] == "noAvailableCouriers"


def test_unrecognized_address_goes_to_unassigned(client: TestClient, headers: dict) -> None:
    add_parcel(client, headers, ADDRESSES[0])
    bad = add_parcel(client, headers, "Невідома вулиця")
    plan = calculate(client, headers).json()
    assert {"parcelId": bad, "reason": "addressNotRecognized"} in plan["unassigned"]


def test_rescheduled_failed_parcel_leaves_trips_of_old_plan(
    client: TestClient, headers: dict, session: Session
) -> None:
    ids = [add_parcel(client, headers, a) for a in ADDRESSES]
    calculate(client, headers)
    failed = session.get(Parcel, ids[0])
    assert failed is not None
    failed.status = "failed"
    failed.failure_reason = "refused"
    session.flush()
    response = client.post(
        f"/api/v1/parcels/{ids[0]}/reschedule",
        json={"date": TOMORROW.isoformat()},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "new"
    assert session.scalars(select(TripStop).where(TripStop.parcel_id == ids[0])).first() is None
    plan = client.get(PLANS, params={"date": TODAY.isoformat()}, headers=headers).json()
    stops = [s for r in plan["routes"] for t in r["trips"] for s in t["stops"]]
    assert ids[0] not in {s["parcelId"] for s in stops}
    for trip in session.scalars(select(Trip)):
        assert [s.stop_order for s in trip.stops] == list(range(1, len(trip.stops) + 1))


def test_plans_forbidden_for_courier(client: TestClient, session: Session) -> None:
    seed_minimal(session)
    token = client.post(
        "/api/v1/auth/login", json={"phone": "+380672145510", "password": "courier123"}
    ).json()["accessToken"]
    response = client.get(PLANS, params={"date": TODAY.isoformat()}, headers=auth_header(token))
    assert response.status_code == 403


def test_plan_has_default_weights_and_metrics(client: TestClient, headers: dict) -> None:
    for address in ADDRESSES:
        add_parcel(client, headers, address)
    plan = calculate(client, headers).json()
    assert (plan["costWeight"], plan["timeWeight"]) == (0.5, 0.5)
    expected_cost = round(400 + 200 * plan["totalTripMinutes"] / 60, 2)
    assert plan["totalCost"] == pytest.approx(expected_cost, abs=0.01)
    assert plan["avgDeliveryMinutes"] > 0
    stored = client.get(PLANS, params={"date": TODAY.isoformat()}, headers=headers).json()
    for field in ("costWeight", "timeWeight", "totalCost", "avgDeliveryMinutes"):
        assert stored[field] == plan[field]


@pytest.mark.parametrize("weight", [0, 0.3, 1, 0.7])
def test_cost_weight_is_saved_and_time_weight_is_complement(
    client: TestClient, headers: dict, weight: float
) -> None:
    add_parcel(client, headers, ADDRESSES[0])
    response = client.post(
        PLANS, json={"date": TODAY.isoformat(), "costWeight": weight}, headers=headers
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["costWeight"] == pytest.approx(weight)
    assert body["timeWeight"] == pytest.approx(1 - weight)


@pytest.mark.parametrize("weight", [-0.1, 1.1, 0.25, 0.55])
def test_invalid_cost_weight_is_422(client: TestClient, headers: dict, weight: float) -> None:
    add_parcel(client, headers, ADDRESSES[0])
    response = client.post(
        PLANS, json={"date": TODAY.isoformat(), "costWeight": weight}, headers=headers
    )
    assert response.status_code == 422


def test_saved_trips_remember_the_depot_of_the_plan(
    client: TestClient, headers: dict, session: Session
) -> None:
    add_parcel(client, headers, ADDRESSES[0])
    assert calculate(client, headers).status_code == 200
    depot_id = session.scalars(select(Depot.id)).one()
    trips = session.scalars(select(Trip)).all()
    assert trips
    assert {trip.depot_id for trip in trips} == {depot_id}
