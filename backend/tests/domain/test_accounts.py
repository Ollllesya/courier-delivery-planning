import datetime as dt

from app.domain.accounts import (
    AccountStatus,
    account_status,
    temp_password_expired,
)

NOW = dt.datetime(2026, 11, 11, 12, 0, tzinfo=dt.UTC)
FUTURE = NOW + dt.timedelta(days=3)
PAST = NOW - dt.timedelta(minutes=1)
TODAY = dt.date(2026, 11, 11)


def test_permanent_password_is_active() -> None:
    assert account_status(False, None, NOW) is AccountStatus.ACTIVE


def test_unexpired_temp_password_is_pending_first_login() -> None:
    assert account_status(True, FUTURE, NOW) is AccountStatus.PENDING_FIRST_LOGIN


def test_expired_temp_password() -> None:
    assert temp_password_expired(True, PAST, NOW)
    assert account_status(True, PAST, NOW) is AccountStatus.EXPIRED


def test_expired_date_is_ignored_when_password_is_permanent() -> None:
    assert not temp_password_expired(False, PAST, NOW)
