import datetime as dt
import json
import math
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Depot, Trip
from app.domain.clock import today_in
from app.integrations.routing.osm_graph import GraphStore, get_store, reset_store
from tests.api.conftest import auth_header, seed_minimal
from tests.api.test_plans import ADDRESSES, add_parcel
from tests.integrations.osm_helpers import write_tiny_files

DEPOT = "/api/v1/depot"
PLANS = "/api/v1/plans"
TODAY = today_in(get_settings().timezone)
TOMORROW = TODAY + dt.timedelta(days=1)
GRAPH_CENTER = (50.4501, 30.5234)
KNOWN = json.loads(
    (Path(__file__).parents[2] / "app" / "seed" / "kyiv_addresses.json").read_text("utf-8")
)["addresses"]


def _km_from_graph_center(item: dict) -> float:
    dy = (item["lat"] - GRAPH_CENTER[0]) * 111.195
    dx = (item["lng"] - GRAPH_CENTER[1]) * 111.195 * math.cos(math.radians(GRAPH_CENTER[0]))
    return math.hypot(dx, dy)


NEAR = next(a for a in KNOWN if _km_from_graph_center(a) < 1.0)
FAR = next(a for a in KNOWN if _km_from_graph_center(a) > 3.0)


@pytest.fixture
def headers(client: TestClient, session: Session) -> dict[str, str]:
    seed_minimal(session)
    response = client.post(
        "/api/v1/auth/login", json={"login": "dispatcher", "password": "dispatcher123"}
    )
    return auth_header(response.json()["accessToken"])


class RecordingStore(GraphStore):

    def __init__(self, directory: Path) -> None:
        super().__init__(directory)
        self.started: list[tuple[float, float]] = []

    def start_update(self, lat, lng, fetch=None, dist_m=13_500) -> bool:
        if self._updating:
            return False
        self.started.append((lat, lng))
        self._updating = True
        return True


@pytest.fixture
def store(app: FastAPI, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> RecordingStore:
    write_tiny_files(tmp_path)
    recording = RecordingStore(tmp_path)
    monkeypatch.setattr(get_settings(), "travel_time", "osm")
    app.dependency_overrides[get_store] = lambda: recording
    reset_store(recording)
    yield recording
    reset_store(None)


def depots(session: Session) -> list[Depot]:
    return list(session.scalars(select(Depot).order_by(Depot.id)))



def test_get_depot_returns_current_center_and_graph_status(
    client: TestClient, headers: dict
) -> None:
    response = client.get(DEPOT, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Сортувальний центр"
    assert body["configured"] is True
    assert body["address"] == "майдан Незалежності, Київ"
    assert body["coordinate"] == {"lat": 50.4501, "lng": 30.5234}
    assert (body["graphStatus"], body["graphError"]) == ("ready", None)


def _make_depot_unconfigured(session: Session, with_record: bool) -> None:
    depot = session.scalars(select(Depot).order_by(Depot.id.desc())).first()
    assert depot is not None
    if with_record:
        depot.address = None
    else:
        session.delete(depot)
    session.commit()


@pytest.mark.parametrize("with_record", [True, False])
def test_get_depot_without_address_is_not_configured(
    client: TestClient, session: Session, headers: dict, with_record: bool
) -> None:
    _make_depot_unconfigured(session, with_record)
    response = client.get(DEPOT, headers=headers)
    assert response.status_code == 200
    assert response.json() == {"configured": False}


@pytest.mark.parametrize("with_record", [True, False])
def test_calculate_plan_without_configured_depot_is_409(
    client: TestClient, session: Session, headers: dict, with_record: bool
) -> None:
    _make_depot_unconfigured(session, with_record)
    response = client.post(PLANS, json={"date": TODAY.isoformat()}, headers=headers)
    assert response.status_code == 409
    body = response.json()
    assert body["code"] == "depotNotConfigured"
    assert "Вкажіть адресу сортувального центру" in body["message"]


def test_saving_address_configures_old_depot_with_new_record(
    client: TestClient, session: Session, headers: dict
) -> None:
    _make_depot_unconfigured(session, with_record=True)
    response = client.put(
        DEPOT, json={"name": "Центр", "address": NEAR["address"]}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["configured"] is True
    assert len(session.scalars(select(Depot)).all()) == 2


def test_depot_is_forbidden_for_courier_and_needs_token(
    client: TestClient, session: Session
) -> None:
    seed_minimal(session)
    assert client.get(DEPOT).status_code == 401
    token = client.post(
        "/api/v1/auth/login", json={"phone": "+380672145510", "password": "courier123"}
    ).json()["accessToken"]
    assert client.get(DEPOT, headers=auth_header(token)).status_code == 403
    body = {"name": "Новий", "address": NEAR["address"]}
    assert client.put(DEPOT, json=body, headers=auth_header(token)).status_code == 403



def test_put_creates_a_new_row_and_keeps_the_old_one(
    client: TestClient, headers: dict, session: Session
) -> None:
    old = depots(session)[0]
    response = client.put(
        DEPOT, json={"name": "Центр 2", "address": FAR["address"]}, headers=headers
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["name"], body["address"]) == ("Центр 2", FAR["address"])
    assert body["coordinate"]["lat"] == pytest.approx(FAR["lat"], abs=1e-4)
    rows = depots(session)
    assert len(rows) == 2
    assert (rows[0].id, rows[0].name, rows[0].lat) == (old.id, "Сортувальний центр", 50.4501)
    assert client.get(DEPOT, headers=headers).json()["name"] == "Центр 2"


def test_same_address_and_name_change_nothing(
    client: TestClient, headers: dict, session: Session
) -> None:
    body = {"name": "Центр 2", "address": FAR["address"]}
    client.put(DEPOT, json=body, headers=headers)
    again = client.put(DEPOT, json={**body, "address": FAR["address"].upper()}, headers=headers)
    assert again.status_code == 200
    assert len(depots(session)) == 2


def test_unknown_address_is_422_and_center_is_unchanged(
    client: TestClient, headers: dict, session: Session
) -> None:
    response = client.put(
        DEPOT, json={"name": "Центр", "address": "Невідома вулиця"}, headers=headers
    )
    assert response.status_code == 422
    assert response.json()["code"] == "depotAddressNotFound"
    assert len(depots(session)) == 1
    assert client.get(DEPOT, headers=headers).json()["name"] == "Сортувальний центр"


@pytest.mark.parametrize(
    "body",
    [
        {"name": "", "address": "вул. Хрещатик, 1"},
        {"name": "Н" * 121, "address": "вул. Хрещатик, 1"},
        {"name": "Центр", "address": "  "},
        {"name": "Центр", "address": "а" * 201},
    ],
)
def test_name_and_address_limits_are_422(
    client: TestClient, headers: dict, session: Session, body: dict
) -> None:
    assert client.put(DEPOT, json=body, headers=headers).status_code == 422
    assert len(depots(session)) == 1



def test_old_plan_keeps_its_depot_and_new_plan_uses_the_new_one(
    client: TestClient, headers: dict, session: Session
) -> None:
    old_id = depots(session)[0].id
    add_parcel(client, headers, ADDRESSES[0])
    first = client.post(PLANS, json={"date": TODAY.isoformat()}, headers=headers).json()
    assert first["depot"]["coordinate"] == {"lat": 50.4501, "lng": 30.5234}
    client.put(DEPOT, json={"name": "Центр 2", "address": NEAR["address"]}, headers=headers)
    new_id = depots(session)[-1].id
    assert new_id != old_id

    fetched = client.get(PLANS, params={"date": TODAY.isoformat()}, headers=headers).json()
    assert fetched["depot"]["name"] == "Сортувальний центр"
    assert fetched["depot"]["coordinate"] == {"lat": 50.4501, "lng": 30.5234}
    assert {t.depot_id for t in session.scalars(select(Trip))} == {old_id}

    recalculated = client.post(PLANS, json={"date": TODAY.isoformat()}, headers=headers).json()
    assert recalculated["depot"]["name"] == "Центр 2"
    assert {t.depot_id for t in session.scalars(select(Trip))} == {new_id}



def test_center_moved_less_than_1500_m_does_not_reload_the_graph(
    client: TestClient, headers: dict, store: RecordingStore
) -> None:
    response = client.put(
        DEPOT, json={"name": "Ближче", "address": NEAR["address"]}, headers=headers
    )
    assert response.json()["graphStatus"] == "ready"
    assert store.started == []


def test_center_moved_more_than_1500_m_starts_a_background_update(
    client: TestClient, headers: dict, store: RecordingStore
) -> None:
    response = client.put(DEPOT, json={"name": "Далі", "address": FAR["address"]}, headers=headers)
    assert response.status_code == 200
    assert response.json()["graphStatus"] == "updating"
    assert len(store.started) == 1
    assert store.started[0][0] == pytest.approx(FAR["lat"], abs=1e-4)
    client.put(DEPOT, json={"name": "Далі 2", "address": FAR["address"] + " "}, headers=headers)
    assert len(store.started) == 1
    assert client.get(DEPOT, headers=headers).json()["graphStatus"] == "updating"


def test_saving_again_after_failure_restarts_the_download(
    client: TestClient, headers: dict, store: RecordingStore
) -> None:
    body = {"name": "Далі", "address": FAR["address"]}
    client.put(DEPOT, json=body, headers=headers)
    store._updating = False
    store._error = "Не вдалося завантажити карту доріг (OSError)"
    shown = client.get(DEPOT, headers=headers).json()
    assert (shown["graphStatus"], shown["graphError"]) == (
        "failed",
        "Не вдалося завантажити карту доріг (OSError)",
    )
    client.put(DEPOT, json=body, headers=headers)
    assert len(store.started) == 2
    assert client.get(DEPOT, headers=headers).json()["graphStatus"] == "updating"



def test_plan_is_409_while_the_graph_is_updating(
    client: TestClient, headers: dict, store: RecordingStore
) -> None:
    add_parcel(client, headers, ADDRESSES[0])
    store._updating = True
    response = client.post(PLANS, json={"date": TODAY.isoformat()}, headers=headers)
    assert response.status_code == 409
    assert response.json()["code"] == "osmGraphUpdating"
    assert "Оновлюється карта доріг для нового сортувального центру" in response.json()["message"]


def test_plan_is_409_when_the_graph_update_failed(
    client: TestClient, headers: dict, store: RecordingStore
) -> None:
    add_parcel(client, headers, ADDRESSES[0])
    store._error = "Не вдалося завантажити карту доріг (OSError)"
    response = client.post(PLANS, json={"date": TODAY.isoformat()}, headers=headers)
    assert response.status_code == 409
    assert response.json()["code"] == "osmGraphOutdated"


def test_plan_is_409_when_graph_files_are_missing(
    client: TestClient, headers: dict, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "travel_time", "osm")
    reset_store(GraphStore(tmp_path / "немає"))
    add_parcel(client, headers, ADDRESSES[0])
    try:
        response = client.post(PLANS, json={"date": TODAY.isoformat()}, headers=headers)
    finally:
        reset_store(None)
    assert response.status_code == 409
    assert response.json()["code"] == "osmGraphMissing"
    assert response.json()["message"] == "Немає графа доріг: запустіть make osm-graph"
