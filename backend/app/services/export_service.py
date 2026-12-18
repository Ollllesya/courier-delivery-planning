from dataclasses import dataclass
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Courier, Parcel, Plan, Trip
from app.domain.errors import NotFoundError
from app.integrations.export.excel_export import build_excel
from app.integrations.export.model import (
    ExportCourier,
    ExportPlan,
    ExportStop,
    ExportUnassigned,
)
from app.integrations.export.pdf_export import build_pdf
from app.repositories import plan_repository
from app.services.plan_labels import (
    PRIORITY_LABELS,
    TYPE_LABELS,
    describe_status,
    describe_unassigned,
)

XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PDF_TYPE = "application/pdf"


@dataclass(frozen=True, slots=True)
class ExportFile:
    content: bytes
    media_type: str
    file_name: str


def _parcels_by_id(db: Session, plan: Plan) -> dict[str, Parcel]:
    ids = {s.parcel_id for t in plan.trips for s in t.stops} | {
        u.parcel_id for u in plan.unassigned
    }
    if not ids:
        return {}
    return {p.id: p for p in db.scalars(select(Parcel).where(Parcel.id.in_(ids)))}


def _couriers_by_id(db: Session, plan: Plan) -> dict[int, Courier]:
    ids = {t.courier_id for t in plan.trips}
    if not ids:
        return {}
    return {c.id: c for c in db.scalars(select(Courier).where(Courier.id.in_(ids)))}


def _courier_rows(
    plan: Plan, couriers: dict[int, Courier], parcels: dict[str, Parcel]
) -> list[ExportCourier]:
    by_courier: dict[int, list[Trip]] = {}
    for trip in sorted(plan.trips, key=lambda t: (t.courier_id, t.number)):
        by_courier.setdefault(trip.courier_id, []).append(trip)
    result = []
    for courier_id, trips in by_courier.items():
        courier = couriers[courier_id]
        stops = tuple(
            ExportStop(
                trip_number=trip.number,
                stop_order=stop.stop_order,
                parcel_id=stop.parcel_id,
                address=parcels[stop.parcel_id].address,
                weight_kg=parcels[stop.parcel_id].weight_kg,
                priority=PRIORITY_LABELS[parcels[stop.parcel_id].priority],
                status=describe_status(parcels[stop.parcel_id]),
            )
            for trip in trips
            for stop in trip.stops
        )
        finish = max(t.end_time for t in trips).strftime("%H:%M")
        result.append(
            ExportCourier(
                courier.full_name,
                courier.phone,
                TYPE_LABELS[courier.type],
                finish,
                len(trips),
                stops,
            )
        )
    return result


def build_export_plan(db: Session, plan: Plan) -> ExportPlan:
    parcels = _parcels_by_id(db, plan)
    couriers = _courier_rows(plan, _couriers_by_id(db, plan), parcels)
    in_plan = [p for t in plan.trips for s in t.stops for p in [parcels[s.parcel_id]]]
    used = (
        (TYPE_LABELS["car"], plan.couriers_used_car),
        (TYPE_LABELS["bike"], plan.couriers_used_bike),
        (TYPE_LABELS["walk"], plan.couriers_used_walk),
    )
    timezone = get_settings().timezone
    return ExportPlan(
        date=plan.delivery_date,
        created_at=plan.created_at.astimezone(ZoneInfo(timezone)),
        algorithm=plan.algorithm,
        couriers_used=used,
        available_count=plan.available_count,
        parcels_in_plan=len(in_plan),
        parcels_total=len(in_plan) + len(plan.unassigned),
        delivered=sum(p.status == "delivered" for p in in_plan),
        failed=sum(p.status == "failed" for p in in_plan),
        total_trip_minutes=plan.total_trip_minutes,
        cost_weight=plan.cost_weight,
        time_weight=plan.time_weight,
        total_cost=plan.total_cost,
        avg_delivery_minutes=plan.avg_delivery_minutes,
        last_finish_time=max((c.finish_time for c in couriers), default="—"),
        couriers=tuple(couriers),
        unassigned=tuple(
            ExportUnassigned(
                u.parcel_id,
                parcels[u.parcel_id].address,
                describe_unassigned(u.reason, parcels[u.parcel_id]),
            )
            for u in plan.unassigned
        ),
    )


def export_plan(db: Session, plan_id: int, file_format: str) -> ExportFile:
    plan = plan_repository.get(db, plan_id)
    if plan is None:
        raise NotFoundError("План не знайдено", code="planNotFound")
    data = build_export_plan(db, plan)
    if file_format == "pdf":
        return ExportFile(build_pdf(data), PDF_TYPE, f"{data.file_stem}.pdf")
    return ExportFile(build_excel(data), XLSX_TYPE, f"{data.file_stem}.xlsx")
