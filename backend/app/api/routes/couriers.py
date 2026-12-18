import datetime as dt

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import DbSession, require_role
from app.schemas.courier import (
    AvailabilityUpdate,
    CourierCreate,
    CourierCreated,
    CourierOut,
    CourierUpdate,
    Credentials,
)
from app.services import courier_service
from app.services.courier_service import CourierChanges, CourierView

router = APIRouter(
    prefix="/couriers",
    tags=["Кур'єри"],
    dependencies=[Depends(require_role("dispatcher"))],
)


def _out(view: CourierView) -> CourierOut:
    courier = view.courier
    return CourierOut(
        id=courier.id,
        full_name=courier.full_name,
        phone=courier.phone,
        type=courier.type,
        available=view.available,
        account_status=view.account_status.value,
    )


@router.get(
    "",
    response_model=list[CourierOut],
    summary="Усі активні кур'єри; available — доступність на дату (за замовчуванням сьогодні)",
)
def list_couriers(db: DbSession, date: dt.date | None = None) -> list[CourierOut]:
    return [_out(view) for view in courier_service.list_couriers(db, date)]


@router.post(
    "",
    response_model=CourierCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Додати кур'єра (пароль повертається лише тут)",
)
def create_courier(body: CourierCreate, db: DbSession) -> CourierCreated:
    created = courier_service.create_courier(db, body.full_name, body.phone, body.type)
    return CourierCreated(
        courier=_out(created.view),
        credentials=Credentials(login=created.login, temporary_password=created.temporary_password),
    )


@router.post(
    "/availability",
    response_model=list[CourierOut],
    summary="Доступність масово на дату (date не раніше сьогодні)",
)
def set_availability(body: AvailabilityUpdate, db: DbSession) -> list[CourierOut]:
    views = courier_service.set_availability(db, body.date, body.courier_ids, body.available)
    return [_out(view) for view in views]


@router.patch("/{courier_id}", response_model=CourierOut, summary="Змінити дані кур'єра")
def update_courier(courier_id: int, body: CourierUpdate, db: DbSession) -> CourierOut:
    changes = CourierChanges(
        full_name=body.full_name,
        phone=body.phone,
        type=body.type,
    )
    return _out(courier_service.update_courier(db, courier_id, changes))


@router.post(
    "/{courier_id}/reset-password",
    response_model=Credentials,
    summary="Скинути пароль (новий повертається лише тут)",
)
def reset_password(courier_id: int, db: DbSession) -> Credentials:
    login, password = courier_service.reset_password(db, courier_id)
    return Credentials(login=login, temporary_password=password)


@router.delete(
    "/{courier_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Видалити кур'єра (м'яко)"
)
def delete_courier(courier_id: int, db: DbSession) -> Response:
    courier_service.delete_courier(db, courier_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
