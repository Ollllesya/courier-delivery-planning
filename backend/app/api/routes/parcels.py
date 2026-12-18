import datetime as dt
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Form, Query, Response, UploadFile, status
from pydantic import TypeAdapter
from pydantic import ValidationError as PydanticValidationError

from app.api.deps import DbSession, require_role
from app.db.models import Parcel, User
from app.domain.errors import ValidationError
from app.domain.models import ParcelSize, Priority
from app.integrations.excel.reader import MAX_FILE_BYTES
from app.integrations.excel.template import TEMPLATE_PATH
from app.integrations.geocoding.base import Geocoder
from app.integrations.geocoding.factory import get_geocoder
from app.schemas.parcel import (
    CoordinateOut,
    DimensionsCm,
    FieldIssue,
    ImportFix,
    ImportResultOut,
    ImportRowError,
    ParcelCreate,
    ParcelOut,
    ParcelSavedOut,
    ParcelUpdate,
    ParcelValidateRequest,
    ParcelValidationOut,
    RescheduleRequest,
)
from app.services import import_service, parcel_service
from app.services.parcel_service import NewParcel, ParcelChanges, ParcelResult

XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
READ_CHUNK_BYTES = 64 * 1024

DispatcherUser = Annotated[User, Depends(require_role("dispatcher"))]
GeocoderDep = Annotated[Geocoder, Depends(get_geocoder)]

router = APIRouter(
    prefix="/parcels",
    tags=["Посилки"],
    dependencies=[Depends(require_role("dispatcher"))],
)


def _out(parcel: Parcel) -> ParcelOut:
    return ParcelOut(**_fields(parcel))


def _saved_out(result: ParcelResult) -> ParcelSavedOut:
    return ParcelSavedOut(**_fields(result.parcel), warnings=result.warnings)


def _fields(parcel: Parcel) -> dict[str, Any]:
    has_point = parcel.lat is not None and parcel.lng is not None
    return {
        "id": parcel.id,
        "date": parcel.delivery_date,
        "address": parcel.address,
        "city": parcel.city,
        "coordinate": CoordinateOut(lat=parcel.lat, lng=parcel.lng)
        if has_point
        else None,
        "weight_kg": parcel.weight_kg,
        "dimensions_cm": DimensionsCm(
            length=parcel.length_cm, width=parcel.width_cm, height=parcel.height_cm
        ),
        "priority": parcel.priority,
        "status": parcel.status,
        "failure_reason": parcel.failure_reason,
        "failure_comment": parcel.failure_comment,
        "status_changed_at": parcel.status_changed_at,
    }


@router.get("", response_model=list[ParcelOut], summary="Посилки на дату")
def list_parcels(date: Annotated[dt.date, Query()], db: DbSession) -> list[ParcelOut]:
    return [_out(parcel) for parcel in parcel_service.list_parcels(db, date)]


@router.post(
    "",
    response_model=ParcelSavedOut,
    status_code=status.HTTP_201_CREATED,
    summary="Додати посилку (warnings — попередження геокодера)",
)
def create_parcel(
    body: ParcelCreate, db: DbSession, user: DispatcherUser, geocoder: GeocoderDep
) -> ParcelSavedOut:
    dims = body.dimensions_cm
    data = NewParcel(
        id=body.id,
        date=body.date,
        address=body.address,
        city=body.city,
        size=ParcelSize(body.weight_kg, dims.length, dims.width, dims.height),
        priority=Priority(body.priority),
    )
    return _saved_out(parcel_service.create_parcel(db, geocoder, user, data))


@router.post(
    "/validate",
    response_model=ParcelValidationOut,
    summary="Перевірити поля посилки без збереження (помилки біля полів)",
)
def validate_parcel(body: ParcelValidateRequest) -> ParcelValidationOut:
    dims = body.dimensions_cm
    size = ParcelSize(body.weight_kg, dims.length, dims.width, dims.height)
    issues = parcel_service.check_fields(body.address, size)
    return ParcelValidationOut(
        valid=not issues, errors=[FieldIssue(field=f, message=m) for f, m in issues]
    )


@router.get("/import-template", summary="Шаблон Excel для імпорту")
def import_template() -> Response:
    return Response(
        content=TEMPLATE_PATH.read_bytes(),
        media_type=XLSX_TYPE,
        headers={"Content-Disposition": 'attachment; filename="parcels-template.xlsx"'},
    )


async def _read_limited(file: UploadFile) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while chunk := await file.read(READ_CHUNK_BYTES):
        total += len(chunk)
        if total > MAX_FILE_BYTES:
            raise ValidationError("Файл завеликий. Максимальний розмір — 5 МБ", code="fileTooLarge")
        chunks.append(chunk)
    return b"".join(chunks)


_FIXES = TypeAdapter(list[ImportFix])


def _parse_fixes(raw: str | None) -> list[import_service.FixedRow]:
    if not raw:
        return []
    try:
        items = _FIXES.validate_json(raw)
    except PydanticValidationError as error:
        raise ValidationError("Виправлені рядки мають неправильний формат") from error
    return [
        import_service.FixedRow(
            row=item.row,
            address=item.address,
            size=ParcelSize(
                item.weight_kg,
                item.dimensions_cm.length,
                item.dimensions_cm.width,
                item.dimensions_cm.height,
            ),
            priority=Priority(item.priority),
        )
        for item in items
    ]


@router.post("/import", response_model=ImportResultOut, summary="Імпорт посилок з Excel (.xlsx)")
async def import_parcels(
    date: Annotated[dt.date, Query()],
    file: UploadFile,
    db: DbSession,
    user: DispatcherUser,
    geocoder: GeocoderDep,
    fixes: Annotated[str | None, Form()] = None,
) -> ImportResultOut:
    if not (file.filename or "").lower().endswith(".xlsx"):
        raise ValidationError("Потрібен файл Excel у форматі .xlsx")
    content = await _read_limited(file)
    result = import_service.import_parcels(db, geocoder, user, date, content, _parse_fixes(fixes))
    return ImportResultOut(
        imported=result.imported,
        errors=[ImportRowError(row=e.row, message=e.message) for e in result.errors],
        warnings=[
            ImportRowError(row=w.row, message=w.message, code=w.code) for w in result.warnings
        ],
    )


@router.patch("/{parcel_id}", response_model=ParcelSavedOut, summary="Змінити посилку (лише нову)")
def update_parcel(
    parcel_id: str, body: ParcelUpdate, db: DbSession, geocoder: GeocoderDep
) -> ParcelSavedOut:
    size = None
    if body.weight_kg is not None or body.dimensions_cm is not None:
        size = _merged_size(db, parcel_id, body)
    changes = ParcelChanges(
        address=body.address,
        city=body.city,
        size=size,
        priority=Priority(body.priority) if body.priority else None,
    )
    return _saved_out(parcel_service.update_parcel(db, geocoder, parcel_id, changes))


def _merged_size(db: DbSession, parcel_id: str, body: ParcelUpdate) -> ParcelSize:
    parcel = parcel_service.get_parcel(db, parcel_id)
    dims = body.dimensions_cm
    return ParcelSize(
        weight_kg=body.weight_kg if body.weight_kg is not None else parcel.weight_kg,
        length_cm=dims.length if dims else parcel.length_cm,
        width_cm=dims.width if dims else parcel.width_cm,
        height_cm=dims.height if dims else parcel.height_cm,
    )


@router.delete(
    "/{parcel_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Видалити посилку (лише нову)"
)
def delete_parcel(parcel_id: str, db: DbSession) -> Response:
    parcel_service.delete_parcel(db, parcel_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{parcel_id}/reschedule", response_model=ParcelOut, summary="Перенести на іншу дату")
def reschedule_parcel(
    parcel_id: str, body: RescheduleRequest, db: DbSession, user: DispatcherUser
) -> ParcelOut:
    return _out(parcel_service.reschedule_parcel(db, user, parcel_id, body.date))
