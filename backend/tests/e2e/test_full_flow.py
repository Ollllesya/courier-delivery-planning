import datetime as dt
from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook
from sqlalchemy.orm import Session

from app.config import get_settings
from app.domain.clock import today_in
from app.seed.seed import run_seed
from tests.api.conftest import auth_header

API = "/api/v1"
TODAY = today_in(get_settings().timezone)
TOMORROW = TODAY + dt.timedelta(days=1)
NEW_COURIER_PHONE = "+380501112233"
IMPORT_HEADERS = ("Адреса", "Вага, кг", "Довжина, см", "Ширина, см", "Висота, см", "Пріоритет")


def login(client: TestClient, **credentials: str) -> dict:
    response = client.post(f"{API}/auth/login", json=credentials)
    assert response.status_code == 200, response.text
    return response.json()


def parcels_by_id(client: TestClient, headers: dict, date: dt.date) -> dict[str, dict]:
    response = client.get(f"{API}/parcels", params={"date": date.isoformat()}, headers=headers)
    assert response.status_code == 200
    return {p["id"]: p for p in response.json()}


def excel_with_one_bad_row() -> bytes:
    workbook = Workbook()
    sheet = workbook.worksheets[0]
    sheet.append(list(IMPORT_HEADERS))
    sheet.append(["вул. Хрещатик, 10", 2.5, 30, 20, 10, "високий"])
    sheet.append(["вул. Саксаганського, 41", 1, 20, 20, 10, ""])
    sheet.append(["вул. Лаврська, 15", "багато", 20, 20, 10, ""])
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def test_full_scenario(client: TestClient, session: Session) -> None:
    run_seed(session)

    dispatcher = auth_header(
        login(client, login="dispatcher", password="dispatcher123")["accessToken"]
    )
    seeded = parcels_by_id(client, dispatcher, TODAY)
    assert len(seeded) == 148

    couriers = client.get(f"{API}/couriers", headers=dispatcher).json()
    assert len(couriers) == 30
    assert sum(c["available"] for c in couriers) == 26

    created = client.post(
        f"{API}/couriers",
        json={"fullName": "Новий Кур'єр", "phone": NEW_COURIER_PHONE, "type": "bike"},
        headers=dispatcher,
    ).json()
    temporary_password = created["credentials"]["temporaryPassword"]
    assert created["credentials"]["login"] == NEW_COURIER_PHONE
    assert len(temporary_password) == 9
    assert created["courier"]["accountStatus"] == "pendingFirstLogin"

    imported = client.post(
        f"{API}/parcels/import",
        params={"date": TODAY.isoformat()},
        files={"file": ("parcels.xlsx", excel_with_one_bad_row(), "application/octet-stream")},
        headers=dispatcher,
    ).json()
    assert imported["imported"] == 2
    assert [e["row"] for e in imported["errors"]] == [4]

    response = client.post(f"{API}/plans", json={"date": TODAY.isoformat()}, headers=dispatcher)
    assert response.status_code == 200, response.text
    plan = response.json()
    in_plan = {s["parcelId"] for r in plan["routes"] for t in r["trips"] for s in t["stops"]}
    reasons = {u["parcelId"]: u["reason"] for u in plan["unassigned"]}
    assert len(in_plan) + len(reasons) == 150
    assert list(reasons.values()).count("addressNotRecognized") == 2
    assert list(reasons.values()).count("tooBigForAnyType") == 1
    assert plan["totalTripMinutes"] > 0
    assert sum(plan["couriersUsed"].values()) == len(plan["routes"])
    assert plan["availableCount"] == 26

    couriers_by_id = {c["id"]: c for c in client.get(f"{API}/couriers", headers=dispatcher).json()}
    busy = next(
        r
        for r in plan["routes"]
        if couriers_by_id[r["courierId"]]["accountStatus"] == "active"
        and sum(len(t["stops"]) for t in r["trips"]) >= 2
    )
    maria_phone = couriers_by_id[busy["courierId"]]["phone"]
    maria_login = login(client, phone=maria_phone, password="courier123")
    assert maria_login["mustChangePassword"] is False
    maria = auth_header(maria_login["accessToken"])
    route = client.get(f"{API}/me/route", headers=maria).json()
    maria_id = maria_login["courier"]["id"]
    assert maria_id == busy["courierId"]
    planned_route = next(r for r in plan["routes"] if r["courierId"] == maria_id)
    expected = [s["parcelId"] for t in planned_route["trips"] for s in t["stops"]]
    actual = [s["parcel"]["id"] for t in route["trips"] for s in t["stops"]]
    assert actual == expected
    assert [t["number"] for t in route["trips"]] == [t["number"] for t in planned_route["trips"]]
    assert len(actual) >= 2

    first, second = actual[0], actual[1]
    done = client.patch(
        f"{API}/parcels/{first}/status", json={"status": "delivered"}, headers=maria
    )
    assert done.json()["status"] == "delivered"
    failed = client.patch(
        f"{API}/parcels/{second}/status",
        json={"status": "failed", "reason": "refused"},
        headers=maria,
    )
    assert failed.json()["failureReason"] == "refused"

    statuses = parcels_by_id(client, dispatcher, TODAY)
    assert statuses[first]["status"] == "delivered"
    assert statuses[second]["status"] == "failed"

    again = client.post(f"{API}/plans", json={"date": TODAY.isoformat()}, headers=dispatcher)
    assert again.status_code == 409
    assert again.json()["code"] == "planInProgress"

    moved = client.post(
        f"{API}/parcels/{second}/reschedule",
        json={"date": TOMORROW.isoformat()},
        headers=dispatcher,
    )
    assert moved.status_code == 200
    assert moved.json()["status"] == "new"
    assert second not in parcels_by_id(client, dispatcher, TODAY)
    assert parcels_by_id(client, dispatcher, TOMORROW)[second]["status"] == "new"
    refreshed = client.get(f"{API}/me/route", headers=maria).json()
    assert second not in [s["parcel"]["id"] for t in refreshed["trips"] for s in t["stops"]]

    xlsx = client.get(
        f"{API}/plans/{plan['id']}/export", params={"format": "xlsx"}, headers=dispatcher
    )
    assert xlsx.status_code == 200
    assert "Зведення" in load_workbook(BytesIO(xlsx.content)).sheetnames
    pdf = client.get(
        f"{API}/plans/{plan['id']}/export", params={"format": "pdf"}, headers=dispatcher
    )
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")

    first_login = login(client, phone=NEW_COURIER_PHONE, password=temporary_password)
    assert first_login["mustChangePassword"] is True
    restricted = auth_header(first_login["accessToken"])
    blocked = client.get(f"{API}/me/route", headers=restricted)
    assert blocked.status_code == 403
    assert blocked.json()["code"] == "passwordChangeRequired"
    weak = client.post(
        f"{API}/auth/change-password",
        json={"currentPassword": temporary_password, "newPassword": "short"},
        headers=restricted,
    )
    assert weak.status_code == 422
    changed = client.post(
        f"{API}/auth/change-password",
        json={"currentPassword": temporary_password, "newPassword": "Moya-Parol-77"},
        headers=restricted,
    )
    assert changed.status_code == 200
    assert changed.json()["mustChangePassword"] is False
    full = auth_header(changed.json()["accessToken"])
    empty = client.get(f"{API}/me/route", headers=full)
    assert empty.status_code == 200
    assert empty.json()["trips"] == []
    stale = client.get(f"{API}/me/route", headers=restricted)
    assert stale.status_code == 401

    listing = client.get(f"{API}/couriers", headers=dispatcher).json()
    newcomer = next(c for c in listing if c["phone"] == NEW_COURIER_PHONE)
    assert newcomer["accountStatus"] == "active"

    reset = client.post(f"{API}/couriers/{maria_id}/reset-password", headers=dispatcher)
    assert reset.status_code == 200
    assert client.get(f"{API}/me/route", headers=maria).status_code == 401
    relogin = login(client, phone=maria_phone, password=reset.json()["temporaryPassword"])
    assert relogin["mustChangePassword"] is True
