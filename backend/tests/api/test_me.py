import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import ParcelEvent
from app.domain.clock import today_in
from tests.api.conftest import auth_header, seed_minimal
from tests.api.test_plans import ADDRESSES, add_parcel, calculate

TODAY = today_in(get_settings().timezone)
LOGIN = "/api/v1/auth/login"


@pytest.fixture
def setup(client: TestClient, session: Session) -> dict:
    seed_minimal(session)
    token = client.post(LOGIN, json={"login": "dispatcher", "password": "dispatcher123"}).json()
    dispatcher = auth_header(token["accessToken"])
    ids = [add_parcel(client, dispatcher, a) for a in ADDRESSES]
    assert calculate(client, dispatcher).status_code == 200
    maria = client.post(LOGIN, json={"phone": "+380672145510", "password": "courier123"}).json()
    return {"dispatcher": dispatcher, "maria": auth_header(maria["accessToken"]), "ids": ids}


def status(client: TestClient, headers: dict, parcel_id: str, **body: object):
    return client.patch(f"/api/v1/parcels/{parcel_id}/status", json=body, headers=headers)


def test_route_matches_plan(client: TestClient, setup: dict) -> None:
    response = client.get("/api/v1/me/route", headers=setup["maria"])
    assert response.status_code == 200, response.text
    route = response.json()
    assert route["date"] == TODAY.isoformat()
    assert (route["shiftStart"], route["shiftEnd"]) == ("09:00", "18:00")
    assert route["courier"]["fullName"] == "Марія Коваленко"
    stops = [s for t in route["trips"] for s in t["stops"]]
    assert {s["parcel"]["id"] for s in stops} == set(setup["ids"])
    assert all(s["parcel"]["status"] == "assigned" for s in stops)
    plan = client.get(
        "/api/v1/plans", params={"date": TODAY.isoformat()}, headers=setup["dispatcher"]
    ).json()
    plan_ids = [s["parcelId"] for t in plan["routes"][0]["trips"] for s in t["stops"]]
    assert [s["parcel"]["id"] for s in stops] == plan_ids


def test_route_is_empty_without_plan(client: TestClient, session: Session) -> None:
    seed_minimal(session)
    token = client.post(LOGIN, json={"phone": "+380672145510", "password": "courier123"}).json()
    response = client.get("/api/v1/me/route", headers=auth_header(token["accessToken"]))
    assert response.status_code == 200
    assert response.json()["trips"] == []


def test_route_forbidden_for_dispatcher(client: TestClient, setup: dict) -> None:
    assert client.get("/api/v1/me/route", headers=setup["dispatcher"]).status_code == 403


def test_deliver_and_fail_are_visible_to_dispatcher(client: TestClient, setup: dict) -> None:
    first, second = setup["ids"][0], setup["ids"][1]
    assert status(client, setup["maria"], first, status="delivered").json()["status"] == "delivered"
    failed = status(client, setup["maria"], second, status="failed", reason="refused")
    assert failed.json()["failureReason"] == "refused"
    listing = client.get(
        "/api/v1/parcels", params={"date": TODAY.isoformat()}, headers=setup["dispatcher"]
    ).json()
    by_id = {p["id"]: p for p in listing}
    assert by_id[first]["status"] == "delivered"
    assert by_id[second]["status"] == "failed"
    assert by_id[second]["failureReason"] == "refused"


def test_correction_returns_parcel_to_assigned(
    client: TestClient, setup: dict, session: Session
) -> None:
    parcel_id = setup["ids"][0]
    status(client, setup["maria"], parcel_id, status="failed", reason="other", comment="Закрито")
    back = status(client, setup["maria"], parcel_id, status="assigned")
    assert back.json()["status"] == "assigned"
    assert back.json()["failureReason"] is None
    events = session.scalars(
        select(ParcelEvent.event).where(ParcelEvent.parcel_id == parcel_id).order_by(ParcelEvent.id)
    ).all()
    assert list(events)[-3:] == ["assigned", "failed", "reset"]


def test_repeated_status_is_idempotent(client: TestClient, setup: dict) -> None:
    parcel_id = setup["ids"][0]
    assert status(client, setup["maria"], parcel_id, status="delivered").status_code == 200
    assert status(client, setup["maria"], parcel_id, status="delivered").status_code == 200


def test_failed_requires_reason_and_comment_rules(client: TestClient, setup: dict) -> None:
    parcel_id = setup["ids"][0]
    no_reason = status(client, setup["maria"], parcel_id, status="failed")
    assert no_reason.status_code == 422
    other = status(client, setup["maria"], parcel_id, status="failed", reason="other")
    assert other.status_code == 422
    blank = status(client, setup["maria"], parcel_id, status="failed", reason="other", comment="  ")
    assert blank.status_code == 422
    long = status(
        client, setup["maria"], parcel_id, status="failed", reason="refused", comment="я" * 201
    )
    assert long.status_code == 422


def test_foreign_or_unplanned_parcel_is_forbidden(client: TestClient, setup: dict) -> None:
    unplanned = add_parcel(client, setup["dispatcher"], ADDRESSES[0], TODAY + dt.timedelta(days=1))
    response = status(client, setup["maria"], unplanned, status="delivered")
    assert response.status_code == 403


def test_unknown_parcel_is_404_and_dispatcher_is_forbidden(client: TestClient, setup: dict) -> None:
    assert status(client, setup["maria"], "99999", status="delivered").status_code == 404
    response = status(client, setup["dispatcher"], setup["ids"][0], status="delivered")
    assert response.status_code == 403


def test_recalculation_blocked_after_courier_started(client: TestClient, setup: dict) -> None:
    status(client, setup["maria"], setup["ids"][0], status="delivered")
    response = calculate(client, setup["dispatcher"])
    assert response.status_code == 409
    assert response.json()["code"] == "planInProgress"
