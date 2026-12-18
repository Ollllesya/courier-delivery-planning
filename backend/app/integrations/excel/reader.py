import io
import zipfile
from dataclasses import dataclass
from xml.etree.ElementTree import ParseError

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from app.domain.errors import ValidationError

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_DATA_ROWS = 2000
MAX_SCANNED_ROWS = 10_000
MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 200
HEADER_ROW = 1

COLUMN_ADDRESS = "Адреса"
COLUMN_WEIGHT = "Вага, кг"
COLUMN_LENGTH = "Довжина, см"
COLUMN_WIDTH = "Ширина, см"
COLUMN_HEIGHT = "Висота, см"
COLUMN_PRIORITY = "Пріоритет"
IMPORT_COLUMNS = (
    COLUMN_ADDRESS,
    COLUMN_WEIGHT,
    COLUMN_LENGTH,
    COLUMN_WIDTH,
    COLUMN_HEIGHT,
    COLUMN_PRIORITY,
)
_BAD_FILE = "Файл не є коректним Excel (.xlsx)"


@dataclass(frozen=True, slots=True)
class RawRow:
    number: int
    values: dict[str, object]


def _check_archive(content: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            entries = archive.infolist()
    except zipfile.BadZipFile as error:
        raise ValidationError(_BAD_FILE) from error
    if (
        len(entries) > MAX_ARCHIVE_ENTRIES
        or sum(e.file_size for e in entries) > MAX_UNCOMPRESSED_BYTES
    ):
        raise ValidationError("Файл завеликий після розпакування")


def _is_empty(value: object) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def read_parcel_rows(content: bytes) -> list[RawRow]:
    if len(content) > MAX_FILE_BYTES:
        raise ValidationError("Файл завеликий. Максимальний розмір — 5 МБ", code="fileTooLarge")
    _check_archive(content)
    try:
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        rows = workbook.worksheets[0].iter_rows(values_only=True, max_row=MAX_SCANNED_ROWS + 1)
        return _collect(rows)
    except (InvalidFileException, ParseError, KeyError, IndexError, OSError) as error:
        raise ValidationError(_BAD_FILE) from error


def _collect(rows: object) -> list[RawRow]:
    iterator = iter(rows)
    header = next(iterator, None)
    if header is None:
        raise ValidationError("Файл порожній")
    names = {str(cell).strip().casefold(): i for i, cell in enumerate(header) if cell is not None}
    positions: dict[str, int] = {}
    missing = []
    for column in IMPORT_COLUMNS:
        index = names.get(column.casefold())
        if index is None:
            missing.append(f"«{column}»")
        else:
            positions[column] = index
    if missing:
        raise ValidationError(f"У файлі немає стовпців: {', '.join(missing)}")

    result: list[RawRow] = []
    for offset, row in enumerate(iterator, start=HEADER_ROW + 1):
        values = {col: (row[i] if i < len(row) else None) for col, i in positions.items()}
        if all(_is_empty(v) for v in values.values()):
            continue
        if len(result) >= MAX_DATA_ROWS:
            raise ValidationError(f"Забагато рядків: максимум {MAX_DATA_ROWS}")
        result.append(RawRow(offset, values))
    return result
