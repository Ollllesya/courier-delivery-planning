import re
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.worksheet.worksheet import Worksheet

from app.integrations.export.model import ExportCourier, ExportPlan, long_date

STOP_HEADERS = ("Рейс", "Зупинка", "Посилка", "Адреса", "Вага, кг", "Пріоритет", "Статус")
STOP_WIDTHS = (8, 10, 12, 44, 10, 12, 50)
COURIER_HEADERS = ("Кур'єр", "Тип", "Телефон", "Рейсів", "Посилок", "Завершення")
SHEET_NAME_LIMIT = 31
_FORBIDDEN_IN_SHEET_NAME = re.compile(r"[\[\]:*?/\\]")
BOLD = Font(bold=True)


def _sheet_name(courier: ExportCourier, used: set[str]) -> str:
    base = (
        _FORBIDDEN_IN_SHEET_NAME.sub(" ", courier.full_name).strip()[:SHEET_NAME_LIMIT] or "Кур'єр"
    )
    name, counter = base, 2
    while name.casefold() in used:
        suffix = f" ({counter})"
        name = base[: SHEET_NAME_LIMIT - len(suffix)] + suffix
        counter += 1
    used.add(name.casefold())
    return name


def _write_header(sheet: Worksheet, headers: tuple[str, ...], widths: tuple[int, ...]) -> None:
    sheet.append(list(headers))
    for cell, width in zip(sheet[sheet.max_row], widths, strict=False):
        cell.font = BOLD
        sheet.column_dimensions[cell.column_letter].width = width


def _summary_sheet(sheet: Worksheet, plan: ExportPlan) -> None:
    sheet.title = "Зведення"
    sheet.append([f"План доставки на {long_date(plan.date)}"])
    sheet["A1"].font = Font(bold=True, size=14)
    sheet.append([])
    for label, value in plan.summary_rows:
        sheet.append([label, value])
        sheet.cell(sheet.max_row, 1).font = BOLD
    sheet.append([])
    _write_header(sheet, COURIER_HEADERS, (34, 30, 18, 10, 10, 14))
    for courier in plan.couriers:
        sheet.append(
            [
                courier.full_name,
                courier.type_label,
                courier.phone,
                courier.trips_count,
                len(courier.stops),
                courier.finish_time,
            ]
        )
    if plan.unassigned:
        sheet.append([])
        sheet.append(["Не ввійшли в план"])
        sheet.cell(sheet.max_row, 1).font = BOLD
        for item in plan.unassigned:
            sheet.append([item.parcel_id, item.address, item.reason])


def _courier_sheet(sheet: Worksheet, courier: ExportCourier) -> None:
    _write_header(sheet, STOP_HEADERS, STOP_WIDTHS)
    for stop in courier.stops:
        sheet.append(
            [
                stop.trip_number,
                stop.stop_order,
                stop.parcel_id,
                stop.address,
                stop.weight_kg,
                stop.priority,
                stop.status,
            ]
        )


def build_excel(plan: ExportPlan) -> bytes:
    workbook = Workbook()
    _summary_sheet(workbook.worksheets[0], plan)
    used: set[str] = {"зведення"}
    for courier in plan.couriers:
        _courier_sheet(workbook.create_sheet(_sheet_name(courier, used)), courier)
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
