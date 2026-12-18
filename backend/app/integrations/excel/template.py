from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

from app.integrations.excel.reader import IMPORT_COLUMNS

TEMPLATE_PATH = (
    Path(__file__).resolve().parents[2] / "resources" / "templates" / "parcels-template.xlsx"
)
COLUMN_WIDTHS = (42, 12, 14, 14, 14, 14)
HELP_LINES = (
    "Як заповнювати файл імпорту посилок",
    "Заповнюйте аркуш «Посилки» з другого рядка; перший рядок (заголовки) не змінюйте.",
    "Адреса — текст до 200 символів, обов'язково з номером будинку, наприклад: вул. Хрещатик, 22.",
    "Вага, кг і розміри, см — додатні числа (десяткові через крапку або кому).",
    "Пріоритет — «середній» або «високий»; якщо порожньо, вважається «середній».",
    "Максимум 2000 рядків, файл до 5 МБ. Рядки з помилками пропускаються, їх номери буде показано.",
)


def build_template() -> bytes:
    workbook = Workbook()
    sheet = workbook.worksheets[0]
    sheet.title = "Посилки"
    sheet.append(list(IMPORT_COLUMNS))
    for cell, width in zip(sheet[1], COLUMN_WIDTHS, strict=True):
        cell.font = Font(bold=True)
        sheet.column_dimensions[cell.column_letter].width = width
    sheet.freeze_panes = "A2"
    help_sheet = workbook.create_sheet("Інструкція")
    for line in HELP_LINES:
        help_sheet.append([line])
    help_sheet["A1"].font = Font(bold=True)
    help_sheet.column_dimensions["A"].width = 110
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


if __name__ == "__main__":
    TEMPLATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    TEMPLATE_PATH.write_bytes(build_template())
