from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Courier, User


def get_user(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_user_by_login(db: Session, login: str) -> User | None:
    return db.scalars(select(User).where(User.login == login, User.is_active)).first()


def get_active_user_by_phone(db: Session, phone: str) -> User | None:
    return db.scalars(select(User).where(User.phone == phone, User.is_active)).first()


def get_courier(db: Session, courier_id: int) -> Courier | None:
    return db.get(Courier, courier_id)


def add_user(db: Session, user: User) -> User:
    db.add(user)
    db.flush()
    return user
