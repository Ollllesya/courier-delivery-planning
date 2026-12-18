import re

from app.domain.errors import ValidationError

_SEPARATORS = re.compile(r"[\s()\-]")
_NORMALIZED = re.compile(r"^\+380\d{9}$")
_LOCAL = re.compile(r"^0\d{9}$")
_NO_PLUS = re.compile(r"^380\d{9}$")


def normalize_phone(raw: str) -> str:
    cleaned = _SEPARATORS.sub("", raw)
    if _NORMALIZED.match(cleaned):
        return cleaned
    if _NO_PLUS.match(cleaned):
        return f"+{cleaned}"
    if _LOCAL.match(cleaned):
        return f"+38{cleaned}"
    raise ValidationError("Невірний формат телефону. Приклад: +380671234567")
