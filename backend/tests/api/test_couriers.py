import datetime as dt
import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import CourierAvailability, User
from app.domain.clock import today_in
from app.seed.seed import seed_courier_types
from tests.api.conftest import auth_header

LOGIN = "/api/v1/auth/login"
COURIERS = "/api/v1/couriers"
TYPES = "/api/v1/courier-types"


@pytest.fixture
def headers(client: TestClient, session: Session, dispatcher: User) -> dict[str, str]:
    seed_courier_types(session)
    response = client.post(LOGIN, json={"login": "dispatcher", "password": "dispatcher123"})
    return auth_header(response.json()["accessToken"])


def _create(client: TestClient, headers: dict[str, str], phone: str = "0671112233") -> dict:
    body = {"fullName": "Іван Петренко", "phone": phone, "type": "bike"}
    response = client.post(COURIERS, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def _login(client: TestClient, phone: str, password: str) -> dict:
    response = client.post(LOGIN, json={"phone": phone, "password": password})
    return {"status": response.status_code, **response.json()}



def test_list_types_has_all_params_in_camel_case(client: TestClient, headers: dict) -> None:
    response = client.get(TYPES, headers=headers)
    assert response.status_code == 200
    items = {item["type"]: item for item in response.json()}
    assert set(items) == {"walk", "bike", "car"}
    assert items["car"]["detourFactor"] == 1.4
    assert items["walk"]["tripMaxVolumeL"] == 40
    assert items["bike"]["maxLegMinutes"] == 25


def test_patch_type_changes_only_given_fields(client: TestClient, headers: dict) -> None:
    response = client.patch(
        f"{TYPES}/walk", json={"speedKmh": 6, "detourFactor": 1.3}, headers=headers
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["speedKmh"], body["detourFactor"], body["loadMinutes"]) == (6, 1.3, 5)


@pytest.mark.parametrize("value", [0.5, 3.5, 0])
def test_detour_factor_outside_1_to_3_is_422(
    client: TestClient, headers: dict, value: float
) -> None:
    response = client.patch(f"{TYPES}/car", json={"detourFactor": value}, headers=headers)
    assert response.status_code == 422
    assert "від 1 до 3" in response.json()["message"]


def test_list_types_has_costs(client: TestClient, headers: dict) -> None:
    items = {item["type"]: item for item in client.get(TYPES, headers=headers).json()}
    costs = {kind: (i["costPerCourier"], i["costPerHour"]) for kind, i in items.items()}
    assert costs == {"walk": (200, 120), "bike": (250, 140), "car": (400, 200)}


def test_patch_costs_accepts_zero_and_two_decimals(client: TestClient, headers: dict) -> None:
    response = client.patch(
        f"{TYPES}/bike", json={"costPerCourier": 0, "costPerHour": 150.55}, headers=headers
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["costPerCourier"], body["costPerHour"]) == (0, 150.55)
    assert body["speedKmh"] == 15


@pytest.mark.parametrize(
    "payload",
    [
        {"costPerCourier": -1},
        {"costPerHour": -0.01},
        {"costPerHour": 10.123},
        {"costPerCourier": 2_000_000},
        {"costPerCourier": "abc"},
    ],
)
def test_invalid_costs_are_422(client: TestClient, headers: dict, payload: dict) -> None:
    response = client.patch(f"{TYPES}/car", json=payload, headers=headers)
    assert response.status_code == 422


@pytest.mark.parametrize("field", ["speedKmh", "tripMaxWeightKg", "serviceMinutes"])
def test_non_positive_params_are_422(client: TestClient, headers: dict, field: str) -> None:
    response = client.patch(f"{TYPES}/car", json={field: 0}, headers=headers)
    assert response.status_code == 422
    assert response.json()["code"] == "validationError"


def test_unknown_type_is_422(client: TestClient, headers: dict) -> None:
    assert client.patch(f"{TYPES}/plane", json={"speedKmh": 5}, headers=headers).status_code == 422



def test_create_courier_returns_password_that_works_for_login(
    client: TestClient, headers: dict
) -> None:
    created = _create(client, headers)
    credentials = created["credentials"]
    assert credentials["login"] == "+380671112233"
    assert len(credentials["temporaryPassword"]) == 9
    assert created["courier"]["accountStatus"] == "pendingFirstLogin"
    assert created["courier"]["available"] is False
    login = _login(client, "0671112233", credentials["temporaryPassword"])
    assert login["status"] == 200
    assert login["mustChangePassword"] is True
    assert login["courier"]["type"] == "bike"


@pytest.mark.parametrize("raw", ["0671112233", "380671112233", "+38 (067) 111-22-33"])
def test_phone_formats_are_normalized_and_duplicates_conflict(
    client: TestClient, headers: dict, raw: str
) -> None:
    _create(client, headers, "+380671112233")
    body = {"fullName": "Дубль", "phone": raw, "type": "car"}
    response = client.post(COURIERS, json=body, headers=headers)
    assert response.status_code == 409
    assert response.json()["message"] == "Кур'єр з таким номером уже існує"


@pytest.mark.parametrize("phone", ["123", "+1555123456", "abc"])
def test_bad_phone_is_422(client: TestClient, headers: dict, phone: str) -> None:
    body = {"fullName": "Хтось", "phone": phone, "type": "car"}
    assert client.post(COURIERS, json=body, headers=headers).status_code == 422


def test_bad_courier_type_is_422(client: TestClient, headers: dict) -> None:
    body = {"fullName": "Хтось", "phone": "0671112233", "type": "plane"}
    assert client.post(COURIERS, json=body, headers=headers).status_code == 422


def test_password_is_shown_only_once_and_never_logged(
    client: TestClient, headers: dict, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.DEBUG):
        created = _create(client, headers)
        password = created["credentials"]["temporaryPassword"]
        listing = client.get(COURIERS, headers=headers)
        patched = client.patch(
            f"{COURIERS}/{created['courier']['id']}", json={"fullName": "Інше"}, headers=headers
        )
    assert password not in listing.text
    assert password not in patched.text
    assert password not in caplog.text


def test_courier_role_has_no_access(client: TestClient, headers: dict) -> None:
    created = _create(client, headers)
    password = created["credentials"]["temporaryPassword"]
    restricted = _login(client, "0671112233", password)["accessToken"]
    new = client.post(
        "/api/v1/auth/change-password",
        json={"currentPassword": password, "newPassword": "Strong2Pass"},
        headers=auth_header(restricted),
    ).json()["accessToken"]
    for url in (COURIERS, TYPES):
        response = client.get(url, headers=auth_header(new))
        assert response.status_code == 403
    assert client.get(COURIERS).status_code == 401



def test_account_status_pending_expired_active(
    client: TestClient, headers: dict, session: Session
) -> None:
    created = _create(client, headers)
    courier_id = created["courier"]["id"]

    def status() -> str:
        items = client.get(COURIERS, headers=headers).json()
        return next(i["accountStatus"] for i in items if i["id"] == courier_id)

    assert status() == "pendingFirstLogin"
    user = session.query(User).filter(User.courier_id == courier_id).one()
    user.temp_password_expires_at = dt.datetime.now(dt.UTC) - dt.timedelta(hours=1)
    session.flush()
    assert status() == "expired"
    user.must_change_password = False
    user.temp_password_expires_at = None
    session.flush()
    assert status() == "active"


def _mark(client: TestClient, headers: dict, ids: list[int], date: dt.date, available: bool = True):
    return client.post(
        f"{COURIERS}/availability",
        json={"date": date.isoformat(), "courierIds": ids, "available": available},
        headers=headers,
    )


def _listing(client: TestClient, headers: dict, date: dt.date | None = None) -> dict[int, bool]:
    params = {"date": date.isoformat()} if date else {}
    response = client.get(COURIERS, params=params, headers=headers)
    return {i["id"]: i["available"] for i in response.json()}


def test_availability_is_stored_per_day_and_days_do_not_overwrite_each_other(
    client: TestClient, headers: dict, session: Session
) -> None:
    courier_id = _create(client, headers)["courier"]["id"]
    today = today_in(get_settings().timezone)
    tomorrow = today + dt.timedelta(days=1)
    assert _mark(client, headers, [courier_id], tomorrow).status_code == 200
    assert _listing(client, headers, tomorrow)[courier_id] is True
    assert _listing(client, headers, today)[courier_id] is False
    assert _mark(client, headers, [courier_id], today).status_code == 200
    assert _listing(client, headers, today)[courier_id] is True
    assert _listing(client, headers, tomorrow)[courier_id] is True
    assert _listing(client, headers)[courier_id] is True
    assert _mark(client, headers, [courier_id], tomorrow, available=False).status_code == 200
    assert _listing(client, headers, tomorrow)[courier_id] is False
    assert _listing(client, headers, today)[courier_id] is True
    rows = session.scalars(
        select(CourierAvailability).where(CourierAvailability.courier_id == courier_id)
    ).all()
    assert [r.date for r in rows] == [today]


def test_marking_twice_does_not_duplicate_rows(
    client: TestClient, headers: dict, session: Session
) -> None:
    courier_id = _create(client, headers)["courier"]["id"]
    today = today_in(get_settings().timezone)
    _mark(client, headers, [courier_id], today)
    assert _mark(client, headers, [courier_id], today).status_code == 200
    count = session.scalars(
        select(CourierAvailability).where(CourierAvailability.courier_id == courier_id)
    ).all()
    assert len(count) == 1


def test_availability_cannot_be_changed_for_a_past_date(client: TestClient, headers: dict) -> None:
    courier_id = _create(client, headers)["courier"]["id"]
    yesterday = today_in(get_settings().timezone) - dt.timedelta(days=1)
    response = _mark(client, headers, [courier_id], yesterday)
    assert response.status_code == 422
    assert response.json()["code"] == "dateInPast"
    assert _listing(client, headers, yesterday)[courier_id] is False


def test_availability_needs_a_date(client: TestClient, headers: dict) -> None:
    body = {"courierIds": [1], "available": True}
    assert client.post(f"{COURIERS}/availability", json=body, headers=headers).status_code == 422


def test_patch_no_longer_changes_availability(client: TestClient, headers: dict) -> None:
    courier_id = _create(client, headers)["courier"]["id"]
    response = client.patch(
        f"{COURIERS}/{courier_id}",
        json={"availableToday": True, "available": True},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["available"] is False


def test_bulk_availability(client: TestClient, headers: dict) -> None:
    ids = [_create(client, headers, f"067111223{n}")["courier"]["id"] for n in range(3)]
    today = today_in(get_settings().timezone)
    response = _mark(client, headers, ids[:2], today)
    assert response.status_code == 200
    assert all(item["available"] for item in response.json())
    listing = _listing(client, headers)
    assert (listing[ids[0]], listing[ids[1]], listing[ids[2]]) == (True, True, False)


def test_bulk_availability_with_unknown_id_changes_nothing(
    client: TestClient, headers: dict
) -> None:
    courier_id = _create(client, headers)["courier"]["id"]
    today = today_in(get_settings().timezone)
    response = _mark(client, headers, [courier_id, 9999], today)
    assert response.status_code == 404
    assert _listing(client, headers)[courier_id] is False


def test_bulk_availability_needs_ids(client: TestClient, headers: dict) -> None:
    body = {
        "date": today_in(get_settings().timezone).isoformat(),
        "courierIds": [],
        "available": True,
    }
    assert client.post(f"{COURIERS}/availability", json=body, headers=headers).status_code == 422



def test_changing_phone_changes_login(client: TestClient, headers: dict) -> None:
    created = _create(client, headers)
    password = created["credentials"]["temporaryPassword"]
    courier_id = created["courier"]["id"]
    response = client.patch(
        f"{COURIERS}/{courier_id}",
        json={"phone": "0509998877", "fullName": "Нове Ім'я"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["phone"] == "+380509998877"
    assert _login(client, "0671112233", password)["status"] == 401
    login = _login(client, "0509998877", password)
    assert login["status"] == 200
    assert login["user"]["fullName"] == "Нове Ім'я"


def test_changing_phone_to_existing_one_conflicts(client: TestClient, headers: dict) -> None:
    _create(client, headers, "0671112233")
    other = _create(client, headers, "0671112244")["courier"]["id"]
    response = client.patch(f"{COURIERS}/{other}", json={"phone": "380671112233"}, headers=headers)
    assert response.status_code == 409


def test_patch_with_same_phone_is_fine(client: TestClient, headers: dict) -> None:
    courier_id = _create(client, headers)["courier"]["id"]
    response = client.patch(
        f"{COURIERS}/{courier_id}", json={"phone": "0671112233"}, headers=headers
    )
    assert response.status_code == 200


def test_patch_unknown_courier_is_404(client: TestClient, headers: dict) -> None:
    assert (
        client.patch(f"{COURIERS}/9999", json={"fullName": "X"}, headers=headers).status_code == 404
    )



def test_reset_password_invalidates_old_password_and_token(
    client: TestClient, headers: dict
) -> None:
    created = _create(client, headers)
    courier_id = created["courier"]["id"]
    old_password = created["credentials"]["temporaryPassword"]
    restricted = _login(client, "0671112233", old_password)["accessToken"]
    new_permanent = client.post(
        "/api/v1/auth/change-password",
        json={"currentPassword": old_password, "newPassword": "Strong2Pass"},
        headers=auth_header(restricted),
    ).json()["accessToken"]
    assert client.get("/_test/any", headers=auth_header(new_permanent)).status_code == 200

    response = client.post(f"{COURIERS}/{courier_id}/reset-password", headers=headers)
    assert response.status_code == 200
    reset = response.json()
    assert reset["login"] == "+380671112233"

    assert client.get("/_test/any", headers=auth_header(new_permanent)).status_code == 401
    assert _login(client, "0671112233", "Strong2Pass")["status"] == 401
    fresh = _login(client, "0671112233", reset["temporaryPassword"])
    assert fresh["status"] == 200
    assert fresh["mustChangePassword"] is True
    status = client.get(COURIERS, headers=headers).json()[0]["accountStatus"]
    assert status == "pendingFirstLogin"


def test_reset_unknown_courier_is_404(client: TestClient, headers: dict) -> None:
    assert client.post(f"{COURIERS}/9999/reset-password", headers=headers).status_code == 404


def test_delete_disables_account_and_frees_phone(client: TestClient, headers: dict) -> None:
    created = _create(client, headers)
    courier_id = created["courier"]["id"]
    password = created["credentials"]["temporaryPassword"]
    restricted = _login(client, "0671112233", password)["accessToken"]
    full = client.post(
        "/api/v1/auth/change-password",
        json={"currentPassword": password, "newPassword": "Strong2Pass"},
        headers=auth_header(restricted),
    ).json()["accessToken"]

    assert client.delete(f"{COURIERS}/{courier_id}", headers=headers).status_code == 204

    assert client.get("/_test/any", headers=auth_header(full)).status_code == 401
    assert _login(client, "0671112233", "Strong2Pass")["status"] == 401
    assert client.get(COURIERS, headers=headers).json() == []
    assert client.delete(f"{COURIERS}/{courier_id}", headers=headers).status_code == 404
    again = _create(client, headers)
    assert again["courier"]["id"] != courier_id
