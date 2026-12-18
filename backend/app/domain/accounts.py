import datetime as dt
from enum import StrEnum


class AccountStatus(StrEnum):
    PENDING_FIRST_LOGIN = "pendingFirstLogin"
    EXPIRED = "expired"
    ACTIVE = "active"


def temp_password_expired(
    must_change_password: bool, expires_at: dt.datetime | None, now: dt.datetime
) -> bool:
    return must_change_password and expires_at is not None and expires_at < now


def account_status(
    must_change_password: bool, expires_at: dt.datetime | None, now: dt.datetime
) -> AccountStatus:
    if temp_password_expired(must_change_password, expires_at, now):
        return AccountStatus.EXPIRED
    return AccountStatus.PENDING_FIRST_LOGIN if must_change_password else AccountStatus.ACTIVE
