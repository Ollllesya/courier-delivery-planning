import datetime as dt
import logging
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.db.models import User
from app.domain.errors import ValidationError
from app.domain.models import Coordinate, ParcelSize, Priority
from app.domain.parcel_rules import parse_priority_uk
from app.domain.validation import (
    MAX_PARCEL_DIMENSION_CM,
    MAX_PARCEL_WEIGHT_KG,
    validate_address,
    validate_positive_number,
)
from app.integrations.excel.reader import (
    COLUMN_ADDRESS,
    COLUMN_HEIGHT,
    COLUMN_LENGTH,
    COLUMN_PRIORITY,
    COLUMN_WEIGHT,
    COLUMN_WIDTH,
    RawRow,
    read_parcel_rows,
)
from app.integrations.geocoding.base import (
    Geocoder,
    GeocodeResult,
    GeocodingUnavailable,
    lookup,
)
from app.repositories import parcel_repository
from app.services import matrix_service
from app.services.parcel_service import DEFAULT_CITY, NewParcel, build_parcel, warning_code

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class RowError:
    row: int
    message: str
    code: str | None = (
        None
    )


@dataclass(frozen=True, slots=True)
class FixedRow:

    row: int
    address: str
    size: ParcelSize
    priority: Priority


@dataclass(slots=True)
class ImportResult:
    imported: int = 0
    errors: list[RowError] = field(default_factory=list)
    warnings: list[RowError] = field(default_factory=list)


def _to_number(label: str, value: object) -> float:
    if isinstance(value, bool):
        raise ValidationError(f"{label} має бути числом")
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip().replace(",", "."))
        except ValueError:
            pass
    raise ValidationError(f"{label} має бути числом")


def _number_cell(row: RawRow, column: str, label: str, upper: float) -> float:
    number = _to_number(label, row.values[column])
    validate_positive_number(label, number, upper)
    return number


def _text_cell(value: object, label: str) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    raise ValidationError(f"{label} має бути текстом")


def _parse_row(row: RawRow, errors: list[RowError]) -> tuple[str, ParcelSize, Priority] | None:
    start = len(errors)
    address = ""
    priority = Priority.MEDIUM
    numbers: dict[str, float] = {}
    try:
        address = validate_address(_text_cell(row.values[COLUMN_ADDRESS], "Адреса"))
    except ValidationError as error:
        errors.append(RowError(row.number, error.message))
    fields = (
        (COLUMN_WEIGHT, "Вага", MAX_PARCEL_WEIGHT_KG),
        (COLUMN_LENGTH, "Довжина", MAX_PARCEL_DIMENSION_CM),
        (COLUMN_WIDTH, "Ширина", MAX_PARCEL_DIMENSION_CM),
        (COLUMN_HEIGHT, "Висота", MAX_PARCEL_DIMENSION_CM),
    )
    for column, label, upper in fields:
        try:
            numbers[column] = _number_cell(row, column, label, upper)
        except ValidationError as error:
            errors.append(RowError(row.number, error.message))
    try:
        priority = parse_priority_uk(_text_cell(row.values[COLUMN_PRIORITY], "Пріоритет"))
    except ValidationError as error:
        errors.append(RowError(row.number, error.message))
    if len(errors) > start:
        return None
    size = ParcelSize(
        weight_kg=numbers[COLUMN_WEIGHT],
        length_cm=numbers[COLUMN_LENGTH],
        width_cm=numbers[COLUMN_WIDTH],
        height_cm=numbers[COLUMN_HEIGHT],
    )
    return address, size, priority


class _FailFast:

    def __init__(self, geocoder: Geocoder) -> None:
        self._geocoder = geocoder
        self._failure: GeocodingUnavailable | None = None

    def geocode(self, address: str, city: str) -> Coordinate | None:
        return self.geocode_detailed(address, city).coordinate

    def geocode_detailed(self, address: str, city: str, bounded: bool = True) -> GeocodeResult:
        if self._failure is not None:
            raise self._failure
        try:
            return lookup(self._geocoder, address, city, bounded)
        except GeocodingUnavailable as error:
            self._failure = error
            raise


def _fixed_to_raw(fix: FixedRow) -> RawRow:
    label = "високий" if fix.priority is Priority.HIGH else "середній"
    return RawRow(
        number=fix.row,
        values={
            COLUMN_ADDRESS: fix.address,
            COLUMN_WEIGHT: fix.size.weight_kg,
            COLUMN_LENGTH: fix.size.length_cm,
            COLUMN_WIDTH: fix.size.width_cm,
            COLUMN_HEIGHT: fix.size.height_cm,
            COLUMN_PRIORITY: label,
        },
    )


def import_parcels(
    db: Session,
    geocoder: Geocoder,
    user: User,
    date: dt.date,
    content: bytes,
    fixes: list[FixedRow] | None = None,
) -> ImportResult:
    rows = read_parcel_rows(content)
    if fixes:
        fixed = {fix.row: _fixed_to_raw(fix) for fix in fixes}
        rows = [fixed.get(row.number, row) for row in rows]
    result = ImportResult()
    parsed = [(row, _parse_row(row, result.errors)) for row in rows]
    valid = [(row.number, item) for row, item in parsed if item is not None]
    geocoder = _FailFast(geocoder)
    next_number = parcel_repository.next_number(db) if valid else 0
    for offset, (row_number, (address, size, priority)) in enumerate(valid):
        data = NewParcel(
            date=date, address=address, size=size, priority=priority, city=DEFAULT_CITY
        )
        parcel, warnings = build_parcel(str(next_number + offset), data, geocoder)
        result.warnings.extend(RowError(row_number, text, warning_code(text)) for text in warnings)
        parcel_repository.add(db, parcel)
        parcel_repository.add_event(db, parcel.id, "created", to_date=date, user_id=user.id)
    db.commit()
    if valid:
        matrix_service.schedule(date)
    result.imported = len(valid)
    result.errors.sort(key=lambda item: item.row)
    result.warnings.sort(key=lambda item: item.row)
    logger.info(
        "Імпорт посилок на %s: додано %s, помилок %s", date, result.imported, len(result.errors)
    )
    return result
