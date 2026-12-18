import datetime as dt

from sqlalchemy.orm import Session

from app.db.models import Courier, User
from app.domain.passwords import validate_dispatcher_password
from app.repositories import user_repository
from app.services.security import hash_password

TEMP_PASSWORD_TTL = dt.timedelta(days=7)


def create_dispatcher(db: Session, login: str, full_name: str, password: str) -> User:
    validate_dispatcher_password(password)
    user = User(
        login=login,
        password_hash=hash_password(password),
        role="dispatcher",
        full_name=full_name,
    )
    return user_repository.add_user(db, user)


def create_courier_account(
    db: Session, courier: Courier, password: str, *, temporary: bool
) -> User:
    user = User(
        phone=courier.phone,
        password_hash=hash_password(password),
        role="courier",
        full_name=courier.full_name,
        courier_id=courier.id,
        must_change_password=temporary,
        temp_password_expires_at=dt.datetime.now(dt.UTC) + TEMP_PASSWORD_TTL if temporary else None,
    )
    return user_repository.add_user(db, user)
