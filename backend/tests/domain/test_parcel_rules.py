import datetime as dt

import pytest

from app.domain.errors import ConflictError, ValidationError
from app.domain.models import ParcelStatus, Priority
from app.domain.parcel_rules import (
    ensure_deletable,
    ensure_editable,
    parse_priority_uk,
    validate_parcel_id,
    validate_reschedule,
)

TODAY = dt.date(2026, 11, 11)
TOMORROW = TODAY + dt.timedelta(days=1)


@pytest.mark.parametrize("value", ["20481", "AB-12_x", " 5 "])
def test_valid_ids(value: str) -> None:
    assert validate_parcel_id(value) == value.strip()


@pytest.mark.parametrize("value", ["", "a b", "x" * 33, "№5", "a/b"])
def test_invalid_ids(value: str) -> None:
    with pytest.raises(ValidationError):
        validate_parcel_id(value)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, Priority.MEDIUM),
        ("", Priority.MEDIUM),
        ("  ", Priority.MEDIUM),
        ("середній", Priority.MEDIUM),
        ("Високий", Priority.HIGH),
        (" ВИСОКИЙ ", Priority.HIGH),
    ],
)
def test_priority_from_excel(raw: str | None, expected: Priority) -> None:
    assert parse_priority_uk(raw) is expected


def test_unknown_priority_is_rejected() -> None:
    with pytest.raises(ValidationError, match="середній"):
        parse_priority_uk("терміново")


@pytest.mark.parametrize(
    "status", [ParcelStatus.ASSIGNED, ParcelStatus.DELIVERED, ParcelStatus.FAILED]
)
def test_only_new_parcels_are_editable_and_deletable(status: ParcelStatus) -> None:
    ensure_editable(ParcelStatus.NEW)
    ensure_deletable(ParcelStatus.NEW)
    with pytest.raises(ConflictError):
        ensure_editable(status)
    with pytest.raises(ConflictError):
        ensure_deletable(status)


@pytest.mark.parametrize("status", [ParcelStatus.NEW, ParcelStatus.FAILED])
def test_reschedule_allowed_for_new_and_failed(status: ParcelStatus) -> None:
    validate_reschedule(status, TODAY, TOMORROW, TODAY)
    validate_reschedule(status, TOMORROW, TODAY, TODAY)


@pytest.mark.parametrize("status", [ParcelStatus.ASSIGNED, ParcelStatus.DELIVERED])
def test_reschedule_rejected_for_assigned_and_delivered(status: ParcelStatus) -> None:
    with pytest.raises(ConflictError):
        validate_reschedule(status, TODAY, TOMORROW, TODAY)


def test_reschedule_to_the_past_or_same_date_is_rejected() -> None:
    with pytest.raises(ValidationError, match="раніше за сьогодні"):
        validate_reschedule(ParcelStatus.FAILED, TODAY, TODAY - dt.timedelta(days=1), TODAY)
    with pytest.raises(ValidationError, match="вже призначена"):
        validate_reschedule(ParcelStatus.FAILED, TOMORROW, TOMORROW, TODAY)


def test_failure_requires_known_reason_and_comment_for_other() -> None:
    from app.domain.parcel_rules import validate_failure

    assert validate_failure("refused", "  ") == ("refused", None)
    assert validate_failure("other", " Закрито ") == ("other", "Закрито")
    for reason, comment in ((None, None), ("bad", None), ("other", " "), ("refused", "я" * 201)):
        with pytest.raises(ValidationError):
            validate_failure(reason, comment)


def test_status_change_rules() -> None:
    from app.domain.parcel_rules import ensure_status_change

    assert ensure_status_change(ParcelStatus.ASSIGNED, ParcelStatus.DELIVERED) is True
    assert ensure_status_change(ParcelStatus.FAILED, ParcelStatus.ASSIGNED) is True
    assert ensure_status_change(ParcelStatus.DELIVERED, ParcelStatus.DELIVERED) is False
    with pytest.raises(ConflictError):
        ensure_status_change(ParcelStatus.NEW, ParcelStatus.DELIVERED)
    with pytest.raises(ConflictError):
        ensure_status_change(ParcelStatus.DELIVERED, ParcelStatus.FAILED)
