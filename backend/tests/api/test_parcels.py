import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Parcel, ParcelEvent, Plan, PlanUnassigned
from app.domain.clock import today_in
from tests.api.conftest import auth_header

PARCELS = "/api/v1/parcels"
TODAY = today_in(get_settings().timezone)
TOMORROW = TODAY + dt.timedelta(days=1)


def body(**overrides: object) -> dict:
    data: dict = {
        "date": TODAY.isoformat(),
        "address": "вул. Хрещатик, 22",
        "weightKg": 1.2,
        "dimensionsCm": {"length": 30, "width": 20, "height": 10},
    }
    data.update(overrides)
    return data


def create(client: TestClient, headers: dict, **overrides: object) -> dict:
    response = client.post(PARCELS, json=body(**overrides), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def set_status(session: Session, parcel_id: str, status: str, **fields: object) -> None:
    parcel = session.get(Parcel, parcel_id)
    assert parcel is not None
    parcel.status = status
    for name, value in fields.items():
        setattr(parcel, name, value)
    session.flush()


def test_create_parcel_geocodes_and_generates_sequential_numbers(
    client: TestClient, dispatcher_headers: dict
) -> None:
    first = create(client, dispatcher_headers)
    second = create(client, dispatcher_headers, address="вул. Володимирська, 10")
    assert first["id"] == "20001"
    assert second["id"] == "20002"
    assert first["status"] == "new"
    assert first["priority"] == "medium"
    assert first["city"] == "Київ"
    assert first["date"] == TODAY.isoformat()
    assert first["dimensionsCm"] == {"length": 30, "width": 20, "height": 10}
    assert 50.3 < first["coordinate"]["lat"] < 50.6
    assert 30.2 < first["coordinate"]["lng"] < 30.8


def test_address_without_house_number_is_not_recognized(
    client: TestClient, dispatcher_headers: dict
) -> None:
    parcel = create(client, dispatcher_headers, address="вул. Хрещатик")
    assert parcel["coordinate"] is None


def test_custom_id_and_duplicate(client: TestClient, dispatcher_headers: dict) -> None:
    assert create(client, dispatcher_headers, id="20481")["id"] == "20481"
    assert create(client, dispatcher_headers)["id"] == "20482"
    response = client.post(PARCELS, json=body(id="20481"), headers=dispatcher_headers)
    assert response.status_code == 409
    assert response.json()["code"] == "conflict"


@pytest.mark.parametrize(
    ("overrides", "fragment"),
    [
        ({"weightKg": 0}, "Вага"),
        ({"weightKg": -3}, "Вага"),
        ({"dimensionsCm": {"length": 0, "width": 1, "height": 1}}, "Довжина"),
        ({"address": "   "}, "Адреса"),
        ({"address": "а" * 201}, "200"),
        ({"id": "bad id!"}, "Номер посилки"),
    ],
)
def test_invalid_parcel_is_422_in_ukrainian(
    client: TestClient, dispatcher_headers: dict, overrides: dict, fragment: str
) -> None:
    response = client.post(PARCELS, json=body(**overrides), headers=dispatcher_headers)
    assert response.status_code == 422
    assert fragment in response.json()["message"]


def test_schema_errors_are_translated(client: TestClient, dispatcher_headers: dict) -> None:
    response = client.post(PARCELS, json={"date": "not-a-date"}, headers=dispatcher_headers)
    assert response.status_code == 422
    message = response.json()["message"]
    assert "date: має бути датою" in message
    assert "address: поле обов'язкове" in message


def test_list_by_date_and_date_is_required(client: TestClient, dispatcher_headers: dict) -> None:
    create(client, dispatcher_headers)
    create(client, dispatcher_headers, date=TOMORROW.isoformat())
    today_list = client.get(PARCELS, params={"date": TODAY.isoformat()}, headers=dispatcher_headers)
    assert [p["date"] for p in today_list.json()] == [TODAY.isoformat()]
    assert client.get(PARCELS, headers=dispatcher_headers).status_code == 422
    empty = client.get(PARCELS, params={"date": "2030-01-01"}, headers=dispatcher_headers)
    assert empty.json() == []


def test_courier_and_anonymous_have_no_access(
    client: TestClient, dispatcher_headers: dict, courier_user: object
) -> None:
    token = client.post(
        "/api/v1/auth/login", json={"phone": "+380672145510", "password": "courier123"}
    ).json()["accessToken"]
    url = f"{PARCELS}?date={TODAY.isoformat()}"
    assert client.get(url, headers=auth_header(token)).status_code == 403
    assert client.post(PARCELS, json=body(), headers=auth_header(token)).status_code == 403
    assert client.get(url).status_code == 401


def test_patch_changes_fields_and_regeocodes_on_new_address(
    client: TestClient, dispatcher_headers: dict
) -> None:
    parcel = create(client, dispatcher_headers)
    url = f"{PARCELS}/{parcel['id']}"
    same = client.patch(url, json={"weightKg": 2.5, "priority": "high"}, headers=dispatcher_headers)
    assert same.status_code == 200
    assert (same.json()["weightKg"], same.json()["priority"]) == (2.5, "high")
    assert same.json()["coordinate"] == parcel["coordinate"]

    moved = client.patch(
        url, json={"address": "вул. Володимирська, 10"}, headers=dispatcher_headers
    )
    assert moved.json()["coordinate"] != parcel["coordinate"]
    lost = client.patch(url, json={"address": "вул. Нема номера"}, headers=dispatcher_headers)
    assert lost.json()["coordinate"] is None


def test_patch_partial_dimensions_keeps_old_values_valid(
    client: TestClient, dispatcher_headers: dict
) -> None:
    parcel = create(client, dispatcher_headers)
    dims = {"length": 50, "width": 20, "height": 10}
    response = client.patch(
        f"{PARCELS}/{parcel['id']}", json={"dimensionsCm": dims}, headers=dispatcher_headers
    )
    assert response.json()["dimensionsCm"] == dims
    assert response.json()["weightKg"] == 1.2


def test_patch_validation_and_unknown(client: TestClient, dispatcher_headers: dict) -> None:
    parcel = create(client, dispatcher_headers)
    bad = client.patch(
        f"{PARCELS}/{parcel['id']}", json={"weightKg": 0}, headers=dispatcher_headers
    )
    assert bad.status_code == 422
    missing = client.patch(f"{PARCELS}/99999", json={"weightKg": 1}, headers=dispatcher_headers)
    assert missing.status_code == 404


@pytest.mark.parametrize("status", ["assigned", "delivered", "failed"])
def test_only_new_parcels_can_be_edited_or_deleted(
    client: TestClient, dispatcher_headers: dict, session: Session, status: str
) -> None:
    parcel = create(client, dispatcher_headers)
    set_status(session, parcel["id"], status)
    url = f"{PARCELS}/{parcel['id']}"
    assert client.patch(url, json={"weightKg": 2}, headers=dispatcher_headers).status_code == 409
    assert client.delete(url, headers=dispatcher_headers).status_code == 409
    assert session.get(Parcel, parcel["id"]) is not None


def test_delete_new_parcel(client: TestClient, dispatcher_headers: dict, session: Session) -> None:
    parcel = create(client, dispatcher_headers)
    url = f"{PARCELS}/{parcel['id']}"
    assert client.delete(url, headers=dispatcher_headers).status_code == 204
    assert client.delete(url, headers=dispatcher_headers).status_code == 404
    assert session.scalars(select(ParcelEvent)).all() == []


def test_delete_parcel_listed_as_unassigned_in_a_plan(
    client: TestClient, dispatcher_headers: dict, session: Session
) -> None:
    parcel = create(client, dispatcher_headers)
    plan = Plan(delivery_date=TODAY, algorithm="alns-v1")
    session.add(plan)
    session.flush()
    session.add(PlanUnassigned(plan_id=plan.id, parcel_id=parcel["id"], reason="unreachable"))
    session.flush()
    assert client.delete(f"{PARCELS}/{parcel['id']}", headers=dispatcher_headers).status_code == 204



def test_reschedule_failed_parcel_resets_it_and_keeps_history(
    client: TestClient, dispatcher_headers: dict, session: Session
) -> None:
    parcel = create(client, dispatcher_headers)
    set_status(
        session, parcel["id"], "failed", failure_reason="refused", failure_comment="Не відчинили"
    )
    response = client.post(
        f"{PARCELS}/{parcel['id']}/reschedule",
        json={"date": TOMORROW.isoformat()},
        headers=dispatcher_headers,
    )
    assert response.status_code == 200
    moved = response.json()
    assert moved["date"] == TOMORROW.isoformat()
    assert moved["status"] == "new"
    assert moved["failureReason"] is None
    assert moved["failureComment"] is None

    events = session.scalars(select(ParcelEvent).where(ParcelEvent.event == "rescheduled")).all()
    assert len(events) == 1
    event = events[0]
    assert (event.from_date, event.to_date) == (TODAY, TOMORROW)
    assert (event.reason, event.comment) == ("refused", "Не відчинили")
    assert event.user_id is not None
    listed = client.get(PARCELS, params={"date": TOMORROW.isoformat()}, headers=dispatcher_headers)
    assert [p["id"] for p in listed.json()] == [parcel["id"]]


def test_reschedule_new_parcel_removes_it_from_old_plan_unassigned_list(
    client: TestClient, dispatcher_headers: dict, session: Session
) -> None:
    parcel = create(client, dispatcher_headers)
    plan = Plan(delivery_date=TODAY, algorithm="alns-v1")
    session.add(plan)
    session.flush()
    session.add(PlanUnassigned(plan_id=plan.id, parcel_id=parcel["id"], reason="unreachable"))
    session.flush()
    client.post(
        f"{PARCELS}/{parcel['id']}/reschedule",
        json={"date": TOMORROW.isoformat()},
        headers=dispatcher_headers,
    )
    assert session.scalars(select(PlanUnassigned)).all() == []


@pytest.mark.parametrize("status", ["assigned", "delivered"])
def test_reschedule_assigned_or_delivered_is_409(
    client: TestClient, dispatcher_headers: dict, session: Session, status: str
) -> None:
    parcel = create(client, dispatcher_headers)
    set_status(session, parcel["id"], status)
    response = client.post(
        f"{PARCELS}/{parcel['id']}/reschedule",
        json={"date": TOMORROW.isoformat()},
        headers=dispatcher_headers,
    )
    assert response.status_code == 409


def test_reschedule_to_past_or_same_date_is_422(
    client: TestClient, dispatcher_headers: dict
) -> None:
    parcel = create(client, dispatcher_headers)
    url = f"{PARCELS}/{parcel['id']}/reschedule"
    yesterday = (TODAY - dt.timedelta(days=1)).isoformat()
    past = client.post(url, json={"date": yesterday}, headers=dispatcher_headers)
    assert past.status_code == 422
    same = client.post(url, json={"date": TODAY.isoformat()}, headers=dispatcher_headers)
    assert same.status_code == 422


def test_reschedule_unknown_parcel_is_404(client: TestClient, dispatcher_headers: dict) -> None:
    response = client.post(
        f"{PARCELS}/nope/reschedule",
        json={"date": TOMORROW.isoformat()},
        headers=dispatcher_headers,
    )
    assert response.status_code == 404


def test_created_event_is_recorded(
    client: TestClient, dispatcher_headers: dict, session: Session
) -> None:
    parcel = create(client, dispatcher_headers)
    event = session.scalars(select(ParcelEvent).where(ParcelEvent.parcel_id == parcel["id"])).one()
    assert (event.event, event.to_date) == ("created", TODAY)
