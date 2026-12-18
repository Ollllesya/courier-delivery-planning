from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Parcel
from app.domain.clock import today_in
from app.integrations.export.excel_export import _sheet_name
from app.integrations.export.model import ExportCourier, format_decimal
from tests.api.conftest import auth_header, seed_minimal
from tests.api.test_plans import ADDRESSES, add_parcel, calculate

TODAY = today_in(get_settings().timezone)
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@pytest.fixture
def planned(client: TestClient, session: Session) -> dict:
    seed_minimal(session)
    token = client.post(
        "/api/v1/auth/login", json={"login": "dispatcher", "password": "dispatcher123"}
    ).json()["accessToken"]
    headers = auth_header(token)
    for address in [*ADDRESSES, "Невідома вулиця"]:
        add_parcel(client, headers, address)
    plan = calculate(client, headers).json()
    return {"headers": headers, "plan": plan}


def export(client: TestClient, planned: dict, file_format: str):
    return client.get(
        f"/api/v1/plans/{planned['plan']['id']}/export",
        params={"format": file_format},
        headers=planned["headers"],
    )


def test_excel_export_has_summary_and_courier_sheets(client: TestClient, planned: dict) -> None:
    response = export(client, planned, "xlsx")
    assert response.status_code == 200
    assert response.headers["content-type"] == XLSX
    assert (
        response.headers["content-disposition"]
        == f'attachment; filename="plan-{TODAY.isoformat()}.xlsx"'
    )
    workbook = load_workbook(BytesIO(response.content))
    assert workbook.sheetnames == ["Зведення", "Марія Коваленко"]
    summary = [row[0] for row in workbook["Зведення"].iter_rows(values_only=True) if row[0]]
    assert any(str(cell).startswith("План доставки на") for cell in summary)
    assert "Сумарний час у дорозі" in summary
    rows = list(workbook["Марія Коваленко"].iter_rows(values_only=True))
    assert rows[0][:3] == ("Рейс", "Зупинка", "Посилка")
    assert len(rows) - 1 == 3
    assert rows[1][6] == "Призначена"


def test_excel_shows_failure_reason_and_comment_for_failed_parcels(
    client: TestClient, planned: dict, session: Session
) -> None:
    stop_parcel = session.scalars(select(Parcel).where(Parcel.status == "assigned")).first()
    assert stop_parcel is not None
    stop_parcel.status = "failed"
    stop_parcel.failure_reason = "refused"
    stop_parcel.failure_comment = "Не замовляв"
    session.flush()
    workbook = load_workbook(BytesIO(export(client, planned, "xlsx").content))
    statuses = [
        row[6] for row in workbook["Марія Коваленко"].iter_rows(min_row=2, values_only=True)
    ]
    assert "Не вдалося доставити — Отримувач відмовився: Не замовляв" in statuses
    assert statuses.count("Призначена") == 2


def test_excel_summary_has_cost_time_and_weights(client: TestClient, planned: dict) -> None:
    workbook = load_workbook(BytesIO(export(client, planned, "xlsx").content))
    summary = {row[0]: row[1] for row in workbook["Зведення"].iter_rows(values_only=True) if row[0]}
    assert "Вартість плану, грн" in summary
    assert "Середній час доставки, хв" in summary
    assert summary["Коефіцієнти важливості"] == "вартість 0,5 · час 0,5"
    cost = planned["plan"]["totalCost"]
    assert str(summary["Вартість плану, грн"]).replace(" ", "").replace(",", ".") == f"{cost:.2f}"


def test_excel_lists_unassigned_parcel_with_reason(client: TestClient, planned: dict) -> None:
    workbook = load_workbook(BytesIO(export(client, planned, "xlsx").content))
    cells = [cell for row in workbook["Зведення"].iter_rows(values_only=True) for cell in row]
    assert "Адресу не розпізнано" in cells


def test_pdf_export_embeds_cyrillic_font(client: TestClient, planned: dict) -> None:
    response = export(client, planned, "pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].endswith(f'plan-{TODAY.isoformat()}.pdf"')
    assert response.content.startswith(b"%PDF")
    assert b"DejaVuSans" in response.content


def test_export_unknown_plan_and_bad_format(client: TestClient, planned: dict) -> None:
    missing = client.get("/api/v1/plans/999999/export", headers=planned["headers"])
    assert missing.status_code == 404
    assert missing.json()["code"] == "planNotFound"
    bad = export(client, planned, "docx")
    assert bad.status_code == 422


def test_export_is_forbidden_for_courier(client: TestClient, planned: dict) -> None:
    token = client.post(
        "/api/v1/auth/login", json={"phone": "+380672145510", "password": "courier123"}
    ).json()["accessToken"]
    response = client.get(
        f"/api/v1/plans/{planned['plan']['id']}/export", headers=auth_header(token)
    )
    assert response.status_code == 403


def test_export_requires_token(client: TestClient, planned: dict) -> None:
    assert client.get(f"/api/v1/plans/{planned['plan']['id']}/export").status_code == 401


def test_sheet_names_are_unique_and_safe() -> None:
    def courier(name: str) -> ExportCourier:
        return ExportCourier(name, "+380000000000", "Авто", "12:00", 1, ())

    used = {"зведення"}
    names = [_sheet_name(courier(n), used) for n in ("Іван/Петренко", "іван петренко", "x" * 50)]
    assert names[0] == "Іван Петренко"
    assert names[1] == "іван петренко (2)"
    assert len(names[2]) <= 31
    assert not any(ch in name for name in names for ch in "[]:*?/\\")


def test_format_decimal_uses_space_and_comma() -> None:
    assert format_decimal(12345.6, 2) == "12 345,60"
    assert format_decimal(0.5, 1) == "0,5"
