import datetime as dt
import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import User
from tests.api.conftest import PHONE, TEMP_PASSWORD, auth_header

LOGIN = "/api/v1/auth/login"
CHANGE = "/api/v1/auth/change-password"
LOGOUT = "/api/v1/auth/logout"


def test_dispatcher_login_success(client: TestClient, dispatcher: User) -> None:
    response = client.post(LOGIN, json={"login": "dispatcher", "password": "dispatcher123"})
    assert response.status_code == 200
    body = response.json()
    assert body["role"] == "dispatcher"
    assert body["mustChangePassword"] is False
    assert body["user"] == {"fullName": "Диспетчер", "role": "dispatcher"}
    assert body["courier"] is None
    assert body["accessToken"]


def test_wrong_password_is_401_with_ukrainian_message(client: TestClient, dispatcher: User) -> None:
    response = client.post(LOGIN, json={"login": "dispatcher", "password": "wrong"})
    assert response.status_code == 401
    assert response.json() == {"code": "unauthorized", "message": "Невірний логін або пароль"}


def test_unknown_login_gives_same_error(client: TestClient) -> None:
    response = client.post(LOGIN, json={"login": "nobody", "password": "whatever1"})
    assert response.status_code == 401
    assert response.json()["message"] == "Невірний логін або пароль"


def test_login_needs_exactly_one_identifier(client: TestClient) -> None:
    assert client.post(LOGIN, json={"password": "x"}).status_code == 422
    both = {"login": "a", "phone": "+380501234567", "password": "x"}
    assert client.post(LOGIN, json=both).status_code == 422


def test_courier_login_by_phone_in_any_format(client: TestClient, courier_user: User) -> None:
    for phone in ("+380672145510", "0672145510", "380672145510", "(067) 214-55-10"):
        response = client.post(LOGIN, json={"phone": phone, "password": "courier123"})
        assert response.status_code == 200, phone
        body = response.json()
        assert body["role"] == "courier"
        assert body["courier"]["phone"] == "+380672145510"
        assert body["courier"]["type"] == "car"


def test_roles_are_enforced(client: TestClient, dispatcher: User, courier_user: User) -> None:
    d = client.post(LOGIN, json={"login": "dispatcher", "password": "dispatcher123"}).json()
    c = client.post(LOGIN, json={"phone": "+380672145510", "password": "courier123"}).json()
    assert client.get("/_test/dispatcher", headers=auth_header(d["accessToken"])).status_code == 200
    forbidden = client.get("/_test/dispatcher", headers=auth_header(c["accessToken"]))
    assert forbidden.status_code == 403
    assert forbidden.json()["code"] == "forbidden"
    assert client.get("/_test/any", headers=auth_header(c["accessToken"])).status_code == 200


def test_no_token_or_garbage_token_is_401(client: TestClient) -> None:
    assert client.get("/_test/any").status_code == 401
    assert client.get("/_test/any", headers=auth_header("garbage")).status_code == 401


def test_temp_password_login_gives_restricted_token(client: TestClient, temp_courier: User) -> None:
    response = client.post(LOGIN, json={"phone": PHONE, "password": TEMP_PASSWORD})
    assert response.status_code == 200
    body = response.json()
    assert body["mustChangePassword"] is True
    blocked = client.get("/_test/any", headers=auth_header(body["accessToken"]))
    assert blocked.status_code == 403
    assert blocked.json() == {
        "code": "passwordChangeRequired",
        "message": "Спочатку встановіть власний пароль",
    }


def _temp_token(client: TestClient) -> str:
    response = client.post(LOGIN, json={"phone": PHONE, "password": TEMP_PASSWORD})
    return str(response.json()["accessToken"])


def test_password_rules_violations_are_422(client: TestClient, temp_courier: User) -> None:
    headers = auth_header(_temp_token(client))
    cases = {
        "short1": "від 8 до 64",
        "onlyletters": "цифру",
        "12345678": "літеру",
        TEMP_PASSWORD: "збігатися",
        "Pass0503880": "номера телефону",
        "а1" * 40: "від 8 до 64",
    }
    for password, fragment in cases.items():
        payload = {"currentPassword": TEMP_PASSWORD, "newPassword": password}
        response = client.post(CHANGE, json=payload, headers=headers)
        assert response.status_code == 422, password
        assert fragment in response.json()["message"], password


def test_wrong_current_password_is_422(client: TestClient, temp_courier: User) -> None:
    response = client.post(
        CHANGE,
        json={"currentPassword": "nope", "newPassword": "Newpass123"},
        headers=auth_header(_temp_token(client)),
    )
    assert response.status_code == 422
    assert response.json()["code"] == "invalidCurrentPassword"


def test_change_password_full_flow(client: TestClient, temp_courier: User) -> None:
    restricted = _temp_token(client)
    response = client.post(
        CHANGE,
        json={"currentPassword": TEMP_PASSWORD, "newPassword": "Newpass123"},
        headers=auth_header(restricted),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["mustChangePassword"] is False

    assert client.get("/_test/any", headers=auth_header(body["accessToken"])).status_code == 200
    assert client.get("/_test/any", headers=auth_header(restricted)).status_code == 401
    old = client.post(LOGIN, json={"phone": PHONE, "password": TEMP_PASSWORD})
    assert old.status_code == 401
    new = client.post(LOGIN, json={"phone": PHONE, "password": "Newpass123"})
    assert new.status_code == 200
    assert new.json()["mustChangePassword"] is False


def test_expired_temp_password_is_401(
    client: TestClient, temp_courier: User, session: Session
) -> None:
    temp_courier.temp_password_expires_at = dt.datetime.now(dt.UTC) - dt.timedelta(minutes=1)
    session.flush()
    response = client.post(LOGIN, json={"phone": PHONE, "password": TEMP_PASSWORD})
    assert response.status_code == 401
    assert response.json() == {
        "code": "temporaryPasswordExpired",
        "message": "Тимчасовий пароль застарів. Зверніться до диспетчера",
    }


def test_expired_temp_password_with_wrong_password_does_not_leak(
    client: TestClient, temp_courier: User, session: Session
) -> None:
    temp_courier.temp_password_expires_at = dt.datetime.now(dt.UTC) - dt.timedelta(minutes=1)
    session.flush()
    response = client.post(LOGIN, json={"phone": PHONE, "password": "wrong"})
    assert response.json()["code"] == "unauthorized"


def test_logout_invalidates_token(client: TestClient, dispatcher: User) -> None:
    token = client.post(LOGIN, json={"login": "dispatcher", "password": "dispatcher123"}).json()[
        "accessToken"
    ]
    assert client.post(LOGOUT, headers=auth_header(token)).status_code == 204
    assert client.get("/_test/any", headers=auth_header(token)).status_code == 401


def test_logout_allowed_with_restricted_token(client: TestClient, temp_courier: User) -> None:
    token = _temp_token(client)
    assert client.post(LOGOUT, headers=auth_header(token)).status_code == 204


def test_deactivated_user_token_stops_working(
    client: TestClient, courier_user: User, session: Session
) -> None:
    token = client.post(LOGIN, json={"phone": "+380672145510", "password": "courier123"}).json()[
        "accessToken"
    ]
    courier_user.is_active = False
    session.flush()
    assert client.get("/_test/any", headers=auth_header(token)).status_code == 401
    relogin = client.post(LOGIN, json={"phone": "+380672145510", "password": "courier123"})
    assert relogin.status_code == 401


def test_five_failures_lock_login_for_a_minute(client: TestClient, dispatcher: User) -> None:
    for _ in range(5):
        client.post(LOGIN, json={"login": "dispatcher", "password": "wrong"})
    locked = client.post(LOGIN, json={"login": "dispatcher", "password": "dispatcher123"})
    assert locked.status_code == 429
    assert locked.json()["code"] == "tooManyAttempts"


def test_unknown_route_uses_error_format(client: TestClient) -> None:
    response = client.get("/api/v1/nothing")
    assert response.status_code == 404
    assert response.json() == {"code": "notFound", "message": "Ресурс не знайдено"}


def test_passwords_and_tokens_are_not_logged(
    client: TestClient, dispatcher: User, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.DEBUG):
        body = client.post(LOGIN, json={"login": "dispatcher", "password": "dispatcher123"}).json()
        client.post(LOGIN, json={"login": "dispatcher", "password": "wrong-pass-xyz"})
    assert "dispatcher123" not in caplog.text
    assert "wrong-pass-xyz" not in caplog.text
    assert body["accessToken"] not in caplog.text
