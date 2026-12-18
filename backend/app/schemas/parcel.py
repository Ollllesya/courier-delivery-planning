import datetime as dt
from typing import Literal

from pydantic import Field

from app.schemas.common import CamelModel

PriorityName = Literal["medium", "high"]
StatusName = Literal["new", "assigned", "delivered", "failed"]


class CoordinateOut(CamelModel):
    lat: float
    lng: float


class DimensionsCm(CamelModel):
    length: float
    width: float
    height: float


class ParcelOut(CamelModel):
    id: str
    date: dt.date
    address: str
    city: str
    coordinate: CoordinateOut | None
    weight_kg: float
    dimensions_cm: DimensionsCm
    priority: PriorityName
    status: StatusName
    failure_reason: str | None
    failure_comment: str | None
    status_changed_at: dt.datetime | None


class ParcelSavedOut(ParcelOut):
    warnings: list[str] = []


class ParcelCreate(CamelModel):
    id: str | None = Field(default=None, max_length=64)
    date: dt.date
    address: str = Field(max_length=1000)
    city: str = Field(default="Київ", max_length=200)
    weight_kg: float
    dimensions_cm: DimensionsCm
    priority: PriorityName = "medium"


class ParcelUpdate(CamelModel):
    address: str | None = Field(default=None, max_length=1000)
    city: str | None = Field(default=None, max_length=200)
    weight_kg: float | None = None
    dimensions_cm: DimensionsCm | None = None
    priority: PriorityName | None = None


class RescheduleRequest(CamelModel):
    date: dt.date


class ImportRowError(CamelModel):
    row: int
    message: str
    code: str | None = None


class ImportResultOut(CamelModel):
    imported: int
    errors: list[ImportRowError]
    warnings: list[ImportRowError] = []


class ParcelValidateRequest(CamelModel):
    address: str = Field(max_length=1000)
    weight_kg: float
    dimensions_cm: DimensionsCm
    priority: PriorityName = "medium"


class FieldIssue(CamelModel):
    field: str
    message: str


class ParcelValidationOut(CamelModel):
    valid: bool
    errors: list[FieldIssue]


class ImportFix(CamelModel):
    row: int = Field(ge=2)
    address: str = Field(max_length=1000)
    weight_kg: float
    dimensions_cm: DimensionsCm
    priority: PriorityName = "medium"
