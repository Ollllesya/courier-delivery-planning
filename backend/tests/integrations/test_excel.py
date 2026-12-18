import io
import zipfile

import pytest
from openpyxl import Workbook, load_workbook

from app.domain.errors import ValidationError
from app.integrations.excel.reader import (
    IMPORT_COLUMNS,
    MAX_DATA_ROWS,
    MAX_FILE_BYTES,
    read_parcel_rows,
)
from app.integrations.excel.template import TEMPLATE_PATH, build_template


def make_xlsx(rows: list[list[object]], header: tuple[str, ...] = IMPORT_COLUMNS) -> bytes:
    workbook = Workbook()
    sheet = workbook.worksheets[0]
    sheet.append(list(header))
    for row in rows:
        sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def test_rows_are_read_with_excel_row_numbers_and_empty_rows_skipped() -> None:
    content = make_xlsx(
        [["вул. А, 1", 1, 10, 10, 10, None], [None] * 6, ["вул. Б, 2", 2, 5, 5, 5, "високий"]]
    )
    rows = read_parcel_rows(content)
    assert [r.number for r in rows] == [2, 4]
    assert rows[1].values["Пріоритет"] == "високий"


def test_columns_may_be_in_any_order_and_extra_columns_are_ignored() -> None:
    header = (
        "Висота, см",
        "Адреса",
        "Коментар",
        "Вага, кг",
        "Довжина, см",
        "Ширина, см",
        "Пріоритет",
    )
    content = make_xlsx([[7, "вул. А, 1", "x", 1.5, 3, 4, None]], header)
    row = read_parcel_rows(content)[0]
    assert (row.values["Адреса"], row.values["Висота, см"], row.values["Вага, кг"]) == (
        "вул. А, 1",
        7,
        1.5,
    )


def test_missing_columns_are_named() -> None:
    content = make_xlsx([], ("Адреса", "Вага, кг"))
    with pytest.raises(ValidationError, match="Довжина, см"):
        read_parcel_rows(content)


def test_not_an_excel_file() -> None:
    with pytest.raises(ValidationError, match="коректним Excel"):
        read_parcel_rows(b"this is not excel")


def test_too_many_rows() -> None:
    content = make_xlsx([[f"вул. А, {i}", 1, 1, 1, 1, None] for i in range(MAX_DATA_ROWS + 1)])
    with pytest.raises(ValidationError, match="Забагато рядків"):
        read_parcel_rows(content)


def test_exactly_max_rows_is_fine() -> None:
    content = make_xlsx([[f"вул. А, {i}", 1, 1, 1, 1, None] for i in range(MAX_DATA_ROWS)])
    assert len(read_parcel_rows(content)) == MAX_DATA_ROWS


def test_file_over_5_mb() -> None:
    with pytest.raises(ValidationError) as error:
        read_parcel_rows(b"0" * (MAX_FILE_BYTES + 1))
    assert error.value.code == "fileTooLarge"


def test_zip_bomb_is_rejected() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/bomb.xml", b"0" * (60 * 1024 * 1024))
    assert len(buffer.getvalue()) < MAX_FILE_BYTES
    with pytest.raises(ValidationError, match="розпакування"):
        read_parcel_rows(buffer.getvalue())


def test_template_file_matches_import_columns_and_is_up_to_date() -> None:
    workbook = load_workbook(io.BytesIO(TEMPLATE_PATH.read_bytes()))
    sheet = workbook.worksheets[0]
    assert [c.value for c in sheet[1]] == list(IMPORT_COLUMNS)
    assert all(c.font.bold for c in sheet[1])
    assert sheet.max_row == 1
    assert read_parcel_rows(TEMPLATE_PATH.read_bytes()) == []
    assert read_parcel_rows(build_template()) == []
