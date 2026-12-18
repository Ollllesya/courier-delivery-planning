import datetime as dt
from typing import Literal

from pydantic import Field, field_validator

from app.schemas.common import CamelModel
from app.schemas.parcel import CoordinateOut

UnassignedReasonName = Literal[
    "addressNotRecognized", "tooBigForAnyType", "unreachable", "notEnoughCouriers"
]


class DepotOut(CamelModel):
    name: str
    coordinate: CoordinateOut


class KindCounts(CamelModel):
    walk: int
    bike: int
    car: int


class PlanStopOut(CamelModel):
    order: int
    parcel_id: str


class PlanTripOut(CamelModel):
    number: int
    start: str
    end: str
    stops: list[PlanStopOut]
    path: list[CoordinateOut] | None = None


class RouteOut(CamelModel):
    courier_id: int
    finish_time: str
    trips: list[PlanTripOut]


class UnassignedOut(CamelModel):
    parcel_id: str
    reason: UnassignedReasonName


class PlanOut(CamelModel):
    id: int
    date: dt.date
    created_at: dt.datetime
    algorithm: str
    depot: DepotOut
    couriers_used: KindCounts
    available_count: int
    total_trip_minutes: int
    cost_weight: float
    time_weight: float
    total_cost: float
    avg_delivery_minutes: float
    routes: list[RouteOut]
    unassigned: list[UnassignedOut]
    shortage: KindCounts | None


class PlanRequest(CamelModel):
    date: dt.date
    cost_weight: float = Field(default=0.5, ge=0, le=1)

    @field_validator("cost_weight")
    @classmethod
    def one_decimal_step(cls, value: float) -> float:
        if abs(value * 10 - round(value * 10)) > 1e-9:
            raise ValueError("Коефіцієнт важливості вартості задається з кроком 0,1")
        return round(value, 1)
