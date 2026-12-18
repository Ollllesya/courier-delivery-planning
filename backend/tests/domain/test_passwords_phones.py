import re

import pytest

from app.domain.errors import ValidationError
from app.domain.passwords import generate_temp_password, validate_new_password
from app.domain.phones import normalize_phone


def test_temp_password_format_and_alphabet() -> None:
    for _ in range(200):
        password = generate_temp_password()
        assert re.fullmatch(r"[A-Za-z2-9]{3}-[A-Za-z2-9]{5}", password)
        assert not set(password) & set("0Oo1lI")


def test_temp_passwords_differ() -> None:
    assert len({generate_temp_password() for _ in range(50)}) > 45


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("+380672145510", "+380672145510"),
        ("0672145510", "+380672145510"),
        ("380672145510", "+380672145510"),
        (" +38 (067) 214-55-10 ", "+380672145510"),
    ],
)
def test_phone_normalization(raw: str, expected: str) -> None:
    assert normalize_phone(raw) == expected


@pytest.mark.parametrize("raw", ["", "12345", "+1555123456", "06721455100", "abc"])
def test_bad_phone_is_rejected(raw: str) -> None:
    with pytest.raises(ValidationError):
        normalize_phone(raw)


def test_good_password_passes() -> None:
    validate_new_password("Newpass123", "Tmp-4Kq7x", "+380503880247")


def test_phone_digits_run_is_blocked_but_short_run_is_ok() -> None:
    with pytest.raises(ValidationError):
        validate_new_password("abc503880", "old", "+380503880247")
    validate_new_password("abc50388", "old", "+380503880247")


def test_long_multibyte_password_is_rejected() -> None:
    with pytest.raises(ValidationError):
        validate_new_password("ж1" * 30, "old", None)
