from sqlalchemy.orm import Session

from app.db.models import CourierType
from app.domain.errors import NotFoundError
from app.domain.validation import validate_cost, validate_detour_factor, validate_type_params
from app.repositories import courier_repository
from app.services import matrix_service

COST_FIELDS = ("cost_per_courier", "cost_per_hour")


def list_types(db: Session) -> list[CourierType]:
    return courier_repository.list_types(db)


def update_type(db: Session, kind: str, changes: dict[str, float]) -> CourierType:
    courier_type = courier_repository.get_type(db, kind)
    if courier_type is None:
        raise NotFoundError("Тип кур'єра не знайдено")
    special = {"detour_factor", *COST_FIELDS}
    validate_type_params({name: v for name, v in changes.items() if name not in special})
    for name in COST_FIELDS:
        if name in changes:
            validate_cost(name, changes[name])
    if "detour_factor" in changes:
        validate_detour_factor(changes["detour_factor"])
    for name, value in changes.items():
        setattr(courier_type, name, value)
    db.commit()
    matrix_service.schedule_all()
    return courier_type
