import datetime as dt
import re

from app.domain.errors import ConflictError, ValidationError
from app.domain.models import ParcelStatus, Priority

PARCEL_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
PRIORITY_LABELS_UK = {"середній": Priority.MEDIUM, "високий": Priority.HIGH}


def validate_parcel_id(parcel_id: str) -> str:
    cleaned = parcel_id.strip()
    if not PARCEL_ID_PATTERN.match(cleaned):
        raise ValidationError(
            "Номер посилки може містити лише літери, цифри, «-» і «_» (до 32 символів)"
        )
    return cleaned


def parse_priority_uk(value: str | None) -> Priority:
    if value is None or not value.strip():
        return Priority.MEDIUM
    priority = PRIORITY_LABELS_UK.get(value.strip().casefold())
    if priority is None:
        raise ValidationError("Пріоритет має бути «середній» або «високий»")
    return priority


def ensure_editable(status: ParcelStatus) -> None:
    if status is not ParcelStatus.NEW:
        raise ConflictError("Змінювати можна лише нові посилки (статус «нова»)")


def ensure_deletable(status: ParcelStatus) -> None:
    if status is not ParcelStatus.NEW:
        raise ConflictError("Видалити можна лише нову посилку (статус «нова»)")


def validate_reschedule(
    status: ParcelStatus, current: dt.date, target: dt.date, today: dt.date
) -> None:
    if status not in (ParcelStatus.FAILED, ParcelStatus.NEW):
        raise ConflictError("Перенести можна лише нову або недоставлену посилку")
    if target < today:
        raise ValidationError("Нова дата не може бути раніше за сьогодні")
    if target == current:
        raise ValidationError("Посилка вже призначена на цю дату")


FAILURE_REASONS = ("recipientAbsent", "refused", "addressNotFound", "other")
MAX_FAILURE_COMMENT = 200


def validate_failure(reason: str | None, comment: str | None) -> tuple[str, str | None]:
    if reason not in FAILURE_REASONS:
        raise ValidationError("Оберіть причину невдалої доставки")
    cleaned = comment.strip() if comment else None
    if reason == "other" and not cleaned:
        raise ValidationError("Для причини «Інша причина» коментар обов'язковий")
    if cleaned and len(cleaned) > MAX_FAILURE_COMMENT:
        raise ValidationError(f"Коментар має містити не більше {MAX_FAILURE_COMMENT} символів")
    return reason, cleaned or None


def ensure_status_change(current: ParcelStatus, target: ParcelStatus) -> bool:
    if current is target:
        return False
    finishing = target in (ParcelStatus.DELIVERED, ParcelStatus.FAILED)
    if finishing and current is ParcelStatus.ASSIGNED:
        return True
    if target is ParcelStatus.ASSIGNED and current in (ParcelStatus.DELIVERED, ParcelStatus.FAILED):
        return True
    raise ConflictError("Цей статус посилки змінити неможливо", code="invalidStatusChange")
