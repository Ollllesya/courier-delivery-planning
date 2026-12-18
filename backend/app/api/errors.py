from typing import cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.domain.errors import (
    ConflictError,
    DomainError,
    ForbiddenError,
    NotFoundError,
    RateLimitError,
    UnauthorizedError,
    ValidationError,
)

_STATUS_BY_ERROR: list[tuple[type[DomainError], int]] = [
    (NotFoundError, 404),
    (ValidationError, 422),
    (ForbiddenError, 403),
    (ConflictError, 409),
    (UnauthorizedError, 401),
    (RateLimitError, 429),
]
_HTTP_MESSAGES = {
    404: ("notFound", "Ресурс не знайдено"),
    405: ("methodNotAllowed", "Метод не підтримується"),
}


def _body(code: str, message: str) -> dict[str, str]:
    return {"code": code, "message": message}


async def _domain_error(_: Request, exc: Exception) -> JSONResponse:
    error = cast(DomainError, exc)
    status = next((s for cls, s in _STATUS_BY_ERROR if isinstance(error, cls)), 400)
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return JSONResponse(_body(error.code, error.message), status_code=status, headers=headers)


_VALIDATION_TEXTS = {
    "missing": "поле обов'язкове",
    "float_parsing": "має бути числом",
    "float_type": "має бути числом",
    "int_parsing": "має бути цілим числом",
    "int_type": "має бути цілим числом",
    "string_type": "має бути текстом",
    "bool_parsing": "має бути так/ні",
    "date_parsing": "має бути датою у форматі РРРР-ММ-ДД",
    "date_type": "має бути датою у форматі РРРР-ММ-ДД",
    "date_from_datetime_parsing": "має бути датою у форматі РРРР-ММ-ДД",
    "literal_error": "недопустиме значення",
    "json_invalid": "некоректний JSON",
    "too_short": "занадто коротке значення",
    "string_too_long": "занадто довге значення",
    "greater_than": "має бути більшим за нуль",
}


async def _request_validation_error(_: Request, exc: Exception) -> JSONResponse:
    error = cast(RequestValidationError, exc)
    parts = []
    for item in error.errors():
        field = ".".join(str(p) for p in item["loc"] if p not in ("body", "query", "path"))
        reason = _VALIDATION_TEXTS.get(item["type"]) or str(item["msg"]).removeprefix(
            "Value error, "
        )
        parts.append(f"{field}: {reason}" if field else reason)
    message = "Некоректні дані запиту: " + "; ".join(parts)
    return JSONResponse(_body("validationError", message), status_code=422)


async def _http_error(_: Request, exc: Exception) -> JSONResponse:
    error = cast(StarletteHTTPException, exc)
    code, message = _HTTP_MESSAGES.get(error.status_code, ("httpError", str(error.detail)))
    return JSONResponse(_body(code, message), status_code=error.status_code)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, _domain_error)
    app.add_exception_handler(RequestValidationError, _request_validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
