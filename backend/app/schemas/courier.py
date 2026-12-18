import datetime as dt
from typing import Literal

from pydantic import Field

from app.schemas.auth import CourierKindName
from app.schemas.common import CamelModel

AccountStatusName = Literal["pendingFirstLogin", "expired", "active"]


class CourierOut(CamelModel):
    id: int
    full_name: str
    phone: str
    type: CourierKindName
    available: bool
    account_status: AccountStatusName


class CourierCreate(CamelModel):
    full_name: str = Field(min_length=1, max_length=120)
    phone: str = Field(min_length=1, max_length=32)
    type: CourierKindName


class CourierUpdate(CamelModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    phone: str | None = Field(default=None, min_length=1, max_length=32)
    type: CourierKindName | None = None


class Credentials(CamelModel):
    login: str
    temporary_password: str


class CourierCreated(CamelModel):
    courier: CourierOut
    credentials: Credentials


class AvailabilityUpdate(CamelModel):
    date: dt.date
    courier_ids: list[int] = Field(min_length=1, max_length=500)
    available: bool
