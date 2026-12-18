from collections.abc import Iterator

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, require_role
from app.db.models import Courier, CourierAvailability, CourierType, User
from app.db.session import get_db
from app.main import create_app
from app.seed.seed import TYPE_PARAMS
from app.services import account_service
from app.services.login_throttle import login_throttle

TEMP_PASSWORD = "Tmp-4Kq7x"
PHONE = "+380503880247"


@pytest.fixture
def app(session: Session) -> Iterator[FastAPI]:
    application = create_app()
    application.dependency_overrides[get_db] = lambda: session

    @application.get("/_test/any")
    def any_user(user: CurrentUser) -> dict[str, str]:
        return {"role": user.role}

    @application.get("/_test/dispatcher")
    def dispatcher_only(_: User = Depends(require_role("dispatcher"))) -> dict[str, str]:
        return {"ok": "yes"}

    login_throttle._failures.clear()
    login_throttle._locked_until.clear()
    yield application


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


@pytest.fixture
def dispatcher(session: Session) -> User:
    return account_service.create_dispatcher(session, "dispatcher", "Диспетчер", "dispatcher123")


def _make_courier(session: Session, phone: str = PHONE) -> Courier:
    if session.get(CourierType, "car") is None:
        session.add(CourierType(type="car", **TYPE_PARAMS["car"]))
        session.flush()
    courier = Courier(full_name="Андрій Шевчук", phone=phone, type="car")
    session.add(courier)
    session.flush()
    return courier


@pytest.fixture
def temp_courier(session: Session) -> User:
    courier = _make_courier(session)
    return account_service.create_courier_account(session, courier, TEMP_PASSWORD, temporary=True)


@pytest.fixture
def courier_user(session: Session) -> User:
    courier = _make_courier(session, "+380672145510")
    return account_service.create_courier_account(session, courier, "courier123", temporary=False)


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def dispatcher_headers(client: TestClient, dispatcher: User) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login", json={"login": "dispatcher", "password": "dispatcher123"}
    )
    return auth_header(response.json()["accessToken"])


def seed_minimal(session: Session) -> None:
    from app.config import get_settings
    from app.domain.clock import today_in
    from app.seed.seed import seed_courier_types, seed_depot, seed_users

    seed_courier_types(session)
    seed_depot(session)
    seed_users(session)
    courier = Courier(
        full_name="Марія Коваленко",
        phone="+380672145510",
        type="car",
    )
    session.add(courier)
    session.flush()
    session.add(CourierAvailability(courier_id=courier.id, date=today_in(get_settings().timezone)))
    account_service.create_courier_account(session, courier, "courier123", temporary=False)
