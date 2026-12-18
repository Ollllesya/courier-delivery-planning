import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import get_settings
from app.domain.clock import today_in
from app.services import matrix_service
from tests.api.conftest import auth_header, seed_minimal
from tests.api.test_import import upload
from tests.integrations.test_excel import make_xlsx

PARCELS = "/api/v1/parcels"
TODAY = today_in(get_settings().timezone)
TOMORROW = TODAY + dt.timedelta(days=1)


@pytest.fixture
def headers(client: TestClient, session: Session) -> dict[str, str]:
    seed_minimal(session)
    response = client.post(
        "/api/v1/auth/login", json={"login": "dispatcher", "password": "dispatcher123"}
    )
    return auth_header(response.json()["accessToken"])


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    seen: list[tuple] = []
    monkeypatch.setattr(matrix_service, "schedule", lambda *dates: seen.append(tuple(dates)))
    monkeypatch.setattr(matrix_service, "schedule_all", lambda: seen.append(("all",)))
    return seen


def body(date: dt.date = TODAY, **extra: object) -> dict:
    return {
        "date": date.isoformat(),
        "address": "вул. Хрещатик, 22",
        "weightKg": 1.0,
        "dimensionsCm": {"length": 20, "width": 20, "height": 10},
        **extra,
    }


def test_create_update_and_delete_schedule_the_date(
    client: TestClient, headers: dict, calls: list
) -> None:
    created = client.post(PARCELS, json=body(), headers=headers).json()
    assert calls == [(TODAY,)]
    client.patch(
        f"{PARCELS}/{created['id']}", json={"address": "вул. Саксаганського, 41"}, headers=headers
    )
    assert calls[-1] == (TODAY,)
    client.delete(f"{PARCELS}/{created['id']}", headers=headers)
    assert calls[-1] == (TODAY,) and len(calls) == 3


def test_import_schedules_the_date_once(client: TestClient, headers: dict, calls: list) -> None:
    content = make_xlsx([["вул. Хрещатик, 22", 1, 20, 20, 10, None]] * 5)
    response = upload(client, headers, content)
    assert response.status_code == 200
    assert calls == [(TODAY,)]


def test_reschedule_schedules_both_dates(
    client: TestClient, headers: dict, calls: list, session: Session
) -> None:
    created = client.post(PARCELS, json=body(), headers=headers).json()
    calls.clear()
    client.post(
        f"{PARCELS}/{created['id']}/reschedule",
        json={"date": TOMORROW.isoformat()},
        headers=headers,
    )
    assert calls == [(TODAY, TOMORROW)]


def test_changing_courier_type_or_depot_schedules_all_dates(
    client: TestClient, headers: dict, calls: list
) -> None:
    client.patch("/api/v1/courier-types/car", json={"speedKmh": 30}, headers=headers)
    assert calls == [("all",)]
    calls.clear()
    response = client.put(
        "/api/v1/depot", json={"name": "Центр 2", "address": "вул. Хрещатик, 1"}, headers=headers
    )
    assert response.status_code == 200
    assert calls == [("all",)]
