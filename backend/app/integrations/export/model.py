import datetime as dt
from dataclasses import dataclass

UKRAINIAN_MONTHS = (
    "січня", "лютого", "березня", "квітня", "травня", "червня",
    "липня", "серпня", "вересня", "жовтня", "листопада", "грудня",
)


def long_date(value: dt.date) -> str:
    return f"{value.day} {UKRAINIAN_MONTHS[value.month - 1]} {value.year}"


def format_minutes(total: int) -> str:
    hours, minutes = divmod(total, 60)
    return f"{hours} год {minutes} хв" if hours else f"{minutes} хв"


def format_decimal(value: float, digits: int) -> str:
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


@dataclass(frozen=True, slots=True)
class ExportStop:
    trip_number: int
    stop_order: int
    parcel_id: str
    address: str
    weight_kg: float
    priority: str
    status: str


@dataclass(frozen=True, slots=True)
class ExportCourier:
    full_name: str
    phone: str
    type_label: str
    finish_time: str
    trips_count: int
    stops: tuple[ExportStop, ...]


@dataclass(frozen=True, slots=True)
class ExportUnassigned:
    parcel_id: str
    address: str
    reason: str


@dataclass(frozen=True, slots=True)
class ExportPlan:
    date: dt.date
    created_at: dt.datetime
    algorithm: str
    couriers_used: tuple[tuple[str, int], ...]
    available_count: int
    parcels_in_plan: int
    parcels_total: int
    delivered: int
    failed: int
    total_trip_minutes: int
    cost_weight: float
    time_weight: float
    total_cost: float
    avg_delivery_minutes: float
    last_finish_time: str
    couriers: tuple[ExportCourier, ...]
    unassigned: tuple[ExportUnassigned, ...]

    @property
    def file_stem(self) -> str:
        return f"plan-{self.date.isoformat()}"

    @property
    def summary_rows(self) -> list[tuple[str, str]]:
        used = " · ".join(f"{label}: {count}" for label, count in self.couriers_used)
        return [
            ("Дата доставки", long_date(self.date)),
            ("Розраховано", self.created_at.strftime("%d.%m.%Y %H:%M")),
            ("Алгоритм", self.algorithm),
            (
                "Кур'єрів залучено",
                f"{sum(c for _, c in self.couriers_used)} з {self.available_count}",
            ),
            ("За типами", used),
            ("Посилок у плані", f"{self.parcels_in_plan} з {self.parcels_total}"),
            ("Доставлено / не вдалося", f"{self.delivered} / {self.failed}"),
            ("Сумарний час у дорозі", format_minutes(self.total_trip_minutes)),
            ("Вартість плану, грн", format_decimal(self.total_cost, 2)),
            ("Середній час доставки, хв", format_decimal(self.avg_delivery_minutes, 1)),
            (
                "Коефіцієнти важливості",
                f"вартість {format_decimal(self.cost_weight, 1)} · "
                f"час {format_decimal(self.time_weight, 1)}",
            ),
            ("Останній кур'єр завершує", self.last_finish_time),
            ("Не ввійшли в план", str(len(self.unassigned))),
        ]
