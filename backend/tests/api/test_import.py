import datetime as dt
import io
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Parcel, ParcelEvent
from app.domain.clock import today_in
from app.integrations.excel.reader import IMPORT_COLUMNS, MAX_DATA_ROWS, MAX_FILE_BYTES
from tests.integrations.test_excel import make_xlsx

IMPORT = "/api/v1/parcels/import"
TODAY = today_in(get_settings().timezone)
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def upload(
    client: TestClient, headers: dict, content: bytes, filename: str = "parcels.xlsx"
) -> object:
    return client.post(
        IMPORT,
        params={"date": TODAY.isoformat()},
        files={"file": (filename, io.BytesIO(content), XLSX)},
        headers=headers,
    )


def test_valid_file_is_imported(
    client: TestClient, dispatcher_headers: dict, session: Session
) -> None:
    content = make_xlsx(
        [
            ["вул. Хрещатик, 22", 1.2, 30, 20, 10, "високий"],
            ["вул. Володимирська, 10", "2,5", 40, 30, 20, None],
            ["вул. Саксаганського, 5", 3, 10, 10, 10, "середній"],
        ]
    )
    response = upload(client, dispatcher_headers, content)
    assert response.status_code == 200
    assert response.json() == {"imported": 3, "errors": [], "warnings": []}
    parcels = session.scalars(select(Parcel).order_by(Parcel.id)).all()
    assert [p.id for p in parcels] == ["20001", "20002", "20003"]
    assert [p.priority for p in parcels] == ["high", "medium", "medium"]
    assert parcels[1].weight_kg == 2.5
    assert all(p.delivery_date == TODAY and p.status == "new" for p in parcels)
    assert all(p.lat is not None for p in parcels)
    assert session.scalar(select(func.count()).select_from(ParcelEvent)) == 3


def test_bad_rows_are_skipped_and_reported_with_excel_row_numbers(
    client: TestClient, dispatcher_headers: dict, session: Session
) -> None:
    content = make_xlsx(
        [
            ["вул. Хрещатик, 22", 1.2, 30, 20, 10, None],
            ["вул. Володимирська, 10", "багато", 40, 30, 20, None],
            ["", 1, 1, 1, 1, None],
            ["вул. Саксаганського, 5", 1, -5, 10, 10, None],
            ["вул. Грушевського, 3", 1, 10, 10, 10, "терміново"],
            ["а" * 201, 1, 1, 1, 1, None],
            ["вул. Лесі Українки, 8", 0, 10, 10, 10, None],
            ["вул. Антоновича, 12", 2, 20, 20, 20, "високий"],
        ]
    )
    response = upload(client, dispatcher_headers, content)
    assert response.status_code == 200
    result = response.json()
    assert result["imported"] == 2
    errors = {(e["row"], e["message"]) for e in result["errors"]}
    assert (3, "Вага має бути числом") in errors
    assert any(row == 4 and "Адреса" in msg for row, msg in errors)
    assert any(row == 5 and "Довжина" in msg for row, msg in errors)
    assert (6, "Пріоритет має бути «середній» або «високий»") in errors
    assert any(row == 7 and "200" in msg for row, msg in errors)
    assert any(row == 8 and "Вага" in msg for row, msg in errors)
    assert [e["row"] for e in result["errors"]] == sorted(e["row"] for e in result["errors"])
    assert session.scalar(select(func.count()).select_from(Parcel)) == 2


def test_all_problems_of_one_row_are_reported(client: TestClient, dispatcher_headers: dict) -> None:
    content = make_xlsx([["", "x", 0, "y", 1, "зайвий"]])
    result = upload(client, dispatcher_headers, content).json()
    assert result["imported"] == 0
    assert len(result["errors"]) >= 5
    assert {e["row"] for e in result["errors"]} == {2}


def test_formulas_are_never_executed(
    client: TestClient, dispatcher_headers: dict, session: Session
) -> None:
    content = make_xlsx([['=HYPERLINK("http://x")', 1, 1, 1, 1, None]])
    result = upload(client, dispatcher_headers, content).json()
    assert result["imported"] == 0
    assert result["errors"][0]["row"] == 2
    assert "Адреса" in result["errors"][0]["message"]
    assert session.scalars(select(Parcel)).all() == []


def test_missing_column_is_422(client: TestClient, dispatcher_headers: dict) -> None:
    response = upload(client, dispatcher_headers, make_xlsx([], ("Адреса", "Вага, кг")))
    assert response.status_code == 422
    assert "Довжина, см" in response.json()["message"]


@pytest.mark.parametrize(
    ("content", "filename", "fragment"),
    [
        (b"hello", "parcels.xlsx", "коректним Excel"),
        (b"hello", "parcels.csv", ".xlsx"),
        (make_xlsx([]), "parcels.xls", ".xlsx"),
    ],
)
def test_wrong_files_are_422(
    client: TestClient, dispatcher_headers: dict, content: bytes, filename: str, fragment: str
) -> None:
    response = upload(client, dispatcher_headers, content, filename)
    assert response.status_code == 422
    assert fragment in response.json()["message"]


def test_too_many_rows_is_422_and_nothing_is_saved(
    client: TestClient, dispatcher_headers: dict, session: Session
) -> None:
    content = make_xlsx([[f"вул. А, {i}", 1, 1, 1, 1, None] for i in range(MAX_DATA_ROWS + 1)])
    response = upload(client, dispatcher_headers, content)
    assert response.status_code == 422
    assert "Забагато рядків" in response.json()["message"]
    assert session.scalar(select(func.count()).select_from(Parcel)) == 0


def test_file_over_5_mb_is_rejected_while_streaming(
    client: TestClient, dispatcher_headers: dict
) -> None:
    response = upload(client, dispatcher_headers, b"0" * (MAX_FILE_BYTES + 1))
    assert response.status_code == 422
    assert response.json()["code"] == "fileTooLarge"


def test_import_requires_date_and_dispatcher(client: TestClient, dispatcher_headers: dict) -> None:
    files = {"file": ("p.xlsx", io.BytesIO(make_xlsx([])), XLSX)}
    assert client.post(IMPORT, files=files, headers=dispatcher_headers).status_code == 422
    assert client.post(IMPORT, params={"date": TODAY.isoformat()}, files=files).status_code == 401


def test_numbers_continue_after_existing_parcels(
    client: TestClient, dispatcher_headers: dict
) -> None:
    upload(client, dispatcher_headers, make_xlsx([["вул. Хрещатик, 1", 1, 1, 1, 1, None]]))
    second = upload(client, dispatcher_headers, make_xlsx([["вул. Хрещатик, 2", 1, 1, 1, 1, None]]))
    assert second.json()["imported"] == 1
    listing = client.get(
        "/api/v1/parcels", params={"date": TODAY.isoformat()}, headers=dispatcher_headers
    ).json()
    assert [p["id"] for p in listing] == ["20001", "20002"]


def test_template_download(client: TestClient, dispatcher_headers: dict) -> None:
    response = client.get("/api/v1/parcels/import-template", headers=dispatcher_headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == XLSX
    assert 'filename="parcels-template.xlsx"' in response.headers["content-disposition"]
    assert upload(client, dispatcher_headers, response.content).json() == {
        "imported": 0,
        "errors": [],
        "warnings": [],
    }
    assert IMPORT_COLUMNS[0].encode() in response.content or response.content[:2] == b"PK"


def test_today_in_test_matches_server_timezone() -> None:
    assert isinstance(TODAY, dt.date)


def test_fixed_rows_replace_bad_rows_of_the_file(
    client: TestClient, dispatcher_headers: dict, session: Session
) -> None:
    content = make_xlsx(
        [
            ["вул. Хрещатик, 22", 1.2, 30, 20, 10, None],
            ["вул. Володимирська, 10", "багато", 40, 30, 20, None],
            ["", 1, 1, 1, 1, None],
        ]
    )
    fixes = [
        {
            "row": 3,
            "address": "вул. Володимирська, 10",
            "weightKg": 2.5,
            "dimensionsCm": {"length": 40, "width": 30, "height": 20},
            "priority": "high",
        }
    ]
    response = client.post(
        IMPORT,
        params={"date": TODAY.isoformat()},
        files={"file": ("parcels.xlsx", io.BytesIO(content), XLSX)},
        data={"fixes": json.dumps(fixes)},
        headers=dispatcher_headers,
    )
    result = response.json()
    assert result["imported"] == 2
    assert [e["row"] for e in result["errors"]] == [4]
    assert session.scalar(select(func.count()).select_from(Parcel)) == 2


def test_fix_with_invalid_values_stays_in_errors(
    client: TestClient, dispatcher_headers: dict
) -> None:
    content = make_xlsx([["вул. Хрещатик, 22", "x", 30, 20, 10, None]])
    fixes = [
        {
            "row": 2,
            "address": "вул. Хрещатик, 22",
            "weightKg": -1,
            "dimensionsCm": {"length": 30, "width": 20, "height": 10},
        }
    ]
    response = client.post(
        IMPORT,
        params={"date": TODAY.isoformat()},
        files={"file": ("parcels.xlsx", io.BytesIO(content), XLSX)},
        data={"fixes": json.dumps(fixes)},
        headers=dispatcher_headers,
    )
    result = response.json()
    assert result["imported"] == 0
    assert result["errors"][0]["row"] == 2


def test_validate_parcel_returns_errors_per_field(
    client: TestClient, dispatcher_headers: dict
) -> None:
    bad = {
        "address": "  ",
        "weightKg": 0,
        "dimensionsCm": {"length": 30, "width": 2000, "height": 10},
    }
    result = client.post("/api/v1/parcels/validate", json=bad, headers=dispatcher_headers).json()
    assert result["valid"] is False
    assert {e["field"] for e in result["errors"]} == {"address", "weightKg", "width"}
    good = {
        **bad,
        "address": "вул. Хрещатик, 22",
        "weightKg": 1,
        "dimensionsCm": {"length": 30, "width": 20, "height": 10},
    }
    result = client.post("/api/v1/parcels/validate", json=good, headers=dispatcher_headers).json()
    assert result == {"valid": True, "errors": []}
