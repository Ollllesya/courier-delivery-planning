
from fastapi import APIRouter, Depends

from app.api.deps import DbSession, require_role
from app.db.models import CourierType
from app.schemas.auth import CourierKindName
from app.schemas.courier_type import CourierTypeOut, CourierTypeUpdate
from app.services import courier_type_service

router = APIRouter(
    prefix="/courier-types",
    tags=["Типи кур'єрів"],
    dependencies=[Depends(require_role("dispatcher"))],
)


def _out(courier_type: CourierType) -> CourierTypeOut:
    return CourierTypeOut.model_validate(courier_type, from_attributes=True)


@router.get("", response_model=list[CourierTypeOut], summary="Параметри всіх типів")
def list_types(db: DbSession) -> list[CourierTypeOut]:
    return [_out(item) for item in courier_type_service.list_types(db)]


@router.patch("/{type}", response_model=CourierTypeOut, summary="Змінити параметри типу")
def update_type(type: CourierKindName, body: CourierTypeUpdate, db: DbSession) -> CourierTypeOut:
    changes = body.model_dump(exclude_none=True)
    return _out(courier_type_service.update_type(db, type, changes))
