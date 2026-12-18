import datetime as dt
import logging
from dataclasses import dataclass
from functools import lru_cache

from sqlalchemy.orm import Session

from app.db.models import Courier, User
from app.domain.accounts import temp_password_expired
from app.domain.errors import UnauthorizedError, ValidationError
from app.domain.passwords import validate_new_password
from app.domain.phones import normalize_phone
from app.repositories import user_repository
from app.services.login_throttle import LoginThrottle, login_throttle
from app.services.security import (
    SCOPE_FULL,
    SCOPE_PASSWORD_CHANGE,
    create_token,
    hash_password,
    verify_password,
)

logger = logging.getLogger(__name__)

WRONG_CREDENTIALS = "Невірний логін або пароль"


@dataclass(frozen=True, slots=True)
class AuthResult:
    access_token: str
    role: str
    must_change_password: bool
    full_name: str
    courier: Courier | None


@lru_cache
def _dummy_hash() -> str:
    return hash_password("dummy-password-for-timing")


def _find_user(db: Session, login: str | None, phone: str | None) -> tuple[str, User | None]:
    if login:
        return f"login:{login}", user_repository.get_user_by_login(db, login)
    try:
        normalized = normalize_phone(phone or "")
    except ValidationError:
        return f"phone:{phone}", None
    return f"phone:{normalized}", user_repository.get_active_user_by_phone(db, normalized)


def _temp_password_expired(user: User) -> bool:
    return temp_password_expired(
        user.must_change_password, user.temp_password_expires_at, dt.datetime.now(dt.UTC)
    )


def _build_result(db: Session, user: User) -> AuthResult:
    courier = user_repository.get_courier(db, user.courier_id) if user.courier_id else None
    scope = SCOPE_PASSWORD_CHANGE if user.must_change_password else SCOPE_FULL
    return AuthResult(
        access_token=create_token(user.id, user.token_version, scope),
        role=user.role,
        must_change_password=user.must_change_password,
        full_name=user.full_name,
        courier=courier,
    )


def login(
    db: Session,
    login: str | None,
    phone: str | None,
    password: str,
    throttle: LoginThrottle = login_throttle,
) -> AuthResult:
    key, user = _find_user(db, login, phone)
    throttle.check(key)
    if user is None:
        verify_password(password, _dummy_hash())
        throttle.record_failure(key)
        raise UnauthorizedError(WRONG_CREDENTIALS)
    if not verify_password(password, user.password_hash):
        throttle.record_failure(key)
        raise UnauthorizedError(WRONG_CREDENTIALS)
    if _temp_password_expired(user):
        raise UnauthorizedError(
            "Тимчасовий пароль застарів. Зверніться до диспетчера",
            code="temporaryPasswordExpired",
        )
    throttle.reset(key)
    user.last_login_at = dt.datetime.now(dt.UTC)
    db.commit()
    logger.info("Вхід користувача id=%s role=%s", user.id, user.role)
    return _build_result(db, user)


def change_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
    throttle: LoginThrottle = login_throttle,
) -> AuthResult:
    key = f"change-password:{user.id}"
    throttle.check(key)
    if _temp_password_expired(user):
        raise UnauthorizedError(
            "Тимчасовий пароль застарів. Зверніться до диспетчера",
            code="temporaryPasswordExpired",
        )
    if not verify_password(current_password, user.password_hash):
        throttle.record_failure(key)
        raise ValidationError("Невірний поточний пароль", code="invalidCurrentPassword")
    validate_new_password(new_password, current_password, user.phone)
    throttle.reset(key)
    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    user.temp_password_expires_at = None
    user.token_version += 1
    db.commit()
    logger.info("Пароль змінено: користувач id=%s", user.id)
    return _build_result(db, user)


def logout(db: Session, user: User) -> None:
    user.token_version += 1
    db.commit()
