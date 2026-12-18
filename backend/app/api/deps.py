from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.models import User
from app.db.session import get_db
from app.domain.errors import ForbiddenError, UnauthorizedError
from app.repositories import user_repository
from app.services.security import SCOPE_FULL, TokenClaims, decode_token

DbSession = Annotated[Session, Depends(get_db)]
_bearer = HTTPBearer(auto_error=False, description="Токен із POST /auth/login")


def _authenticate(
    db: Session, credentials: HTTPAuthorizationCredentials | None
) -> tuple[User, TokenClaims]:
    if credentials is None:
        raise UnauthorizedError("Потрібно увійти в систему")
    claims = decode_token(credentials.credentials)
    user = user_repository.get_user(db, claims.user_id)
    if user is None or not user.is_active or user.token_version != claims.token_version:
        raise UnauthorizedError("Сесія недійсна або завершилась. Увійдіть знову")
    return user, claims


def get_user_any_scope(
    db: DbSession, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]
) -> User:
    return _authenticate(db, credentials)[0]


def get_current_user(
    db: DbSession, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]
) -> User:
    user, claims = _authenticate(db, credentials)
    if claims.scope != SCOPE_FULL:
        raise ForbiddenError("Спочатку встановіть власний пароль", code="passwordChangeRequired")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
AnyScopeUser = Annotated[User, Depends(get_user_any_scope)]


def require_role(role: str) -> Callable[[User], User]:
    def checker(user: CurrentUser) -> User:
        if user.role != role:
            raise ForbiddenError("Недостатньо прав для цієї дії")
        return user

    return checker
