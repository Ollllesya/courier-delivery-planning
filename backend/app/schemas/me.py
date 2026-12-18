import datetime as dt
from typing import Literal

from pydantic import Field

from app.schemas.auth import CourierInfo
from app.schemas.common import CamelModel
from app.schemas.parcel import CoordinateOut, DimensionsCm, PriorityName
from app.schemas.plan import DepotOut

FailureReasonName = Literal["recipientAbsent", "refused", "addressNotFound", "other"]
CourierStatusName = Literal["delivered", "failed", "assigned"]


class RouteParcelOut(CamelModel):
    id: str
    address: str
    city: str
    coordinate: CoordinateOut | None
    weight_kg: float
    dimensions_cm: DimensionsCm
    priority: PriorityName
    status: Literal["new", "assigned", "delivered", "failed"]
    failure_reason: FailureReasonName | None
    failure_comment: str | None


class RouteStopOut(CamelModel):
    id: int
    order: int
    parcel: RouteParcelOut


class RouteTripOut(CamelModel):
    id: int
    number: int
    stops: list[RouteStopOut]
    path: list[CoordinateOut] | None = None


class MyRouteOut(CamelModel):
    date: dt.date
    shift_start: str
    shift_end: str
    courier: CourierInfo
    depot: DepotOut
    trips: list[RouteTripOut]


class StatusUpdate(CamelModel):
    status: CourierStatusName
    reason: FailureReasonName | None = None
    comment: str | None = Field(default=None, max_length=1000)
