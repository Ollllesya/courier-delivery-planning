import secrets

from app.domain.errors import ValidationError

PASSWORD_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789"
TEMP_PASSWORD_GROUPS = (3, 5)
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 64
MAX_PASSWORD_BYTES = 72
PHONE_DIGITS_RUN = 6


def generate_temp_password() -> str:
    groups = (
        "".join(secrets.choice(PASSWORD_ALPHABET) for _ in range(size))
        for size in TEMP_PASSWORD_GROUPS
    )
    return "-".join(groups)


def _contains_phone_digits(password: str, phone: str) -> bool:
    digits = "".join(ch for ch in phone if ch.isdigit())
    runs = {digits[i : i + PHONE_DIGITS_RUN] for i in range(len(digits) - PHONE_DIGITS_RUN + 1)}
    return any(run in password for run in runs)


def validate_new_password(new_password: str, current_password: str, phone: str | None) -> None:
    if not MIN_PASSWORD_LENGTH <= len(new_password) <= MAX_PASSWORD_LENGTH:
        raise ValidationError(
            f"Пароль має містити від {MIN_PASSWORD_LENGTH} до {MAX_PASSWORD_LENGTH} символів"
        )
    if len(new_password.encode()) > MAX_PASSWORD_BYTES:
        raise ValidationError("Пароль занадто довгий. Використайте менше символів")
    if not any(ch.isalpha() for ch in new_password):
        raise ValidationError("Пароль має містити щонайменше одну літеру")
    if not any(ch.isdigit() for ch in new_password):
        raise ValidationError("Пароль має містити щонайменше одну цифру")
    if new_password == current_password:
        raise ValidationError("Новий пароль не може збігатися з поточним (тимчасовим) паролем")
    if phone and _contains_phone_digits(new_password, phone):
        raise ValidationError("Пароль не має містити цифри вашого номера телефону підряд")


def validate_dispatcher_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f"Пароль має містити щонайменше {MIN_PASSWORD_LENGTH} символів")
    if len(password.encode()) > MAX_PASSWORD_BYTES:
        raise ValidationError("Пароль занадто довгий. Використайте менше символів")
