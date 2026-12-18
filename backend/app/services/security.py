import datetime as dt
from dataclasses import dataclass

import bcrypt
import jwt

from app.config import get_settings
from app.domain.errors import UnauthorizedError

JWT_ALGORITHM = "HS256"
FULL_TOKEN_TTL = dt.timedelta(hours=12)
RESTRICTED_TOKEN_TTL = dt.timedelta(minutes=15)
SCOPE_FULL = "full"
SCOPE_PASSWORD_CHANGE = "password_change"


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=get_settings().bcrypt_rounds)
    return bcrypt.hashpw(password.encode(), salt).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


@dataclass(frozen=True, slots=True)
class TokenClaims:
    user_id: int
    token_version: int
    scope: str


def create_token(user_id: int, token_version: int, scope: str) -> str:
    ttl = FULL_TOKEN_TTL if scope == SCOPE_FULL else RESTRICTED_TOKEN_TTL
    now = dt.datetime.now(dt.UTC)
    payload = {
        "sub": str(user_id),
        "ver": token_version,
        "scope": scope,
        "iat": now,
        "exp": now + ttl,
    }
    return jwt.encode(payload, get_settings().jwt_secret, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> TokenClaims:
    try:
        payload = jwt.decode(
            token,
            get_settings().jwt_secret,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "ver", "scope", "exp"]},
        )
        return TokenClaims(
            user_id=int(payload["sub"]),
            token_version=int(payload["ver"]),
            scope=str(payload["scope"]),
        )
    except (jwt.PyJWTError, ValueError) as error:
        raise UnauthorizedError("Сесія недійсна або завершилась. Увійдіть знову") from error
