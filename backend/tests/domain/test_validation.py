import math

import pytest

from app.domain.errors import ValidationError
from app.domain.models import ParcelSize
from app.domain.validation import (
    MAX_ADDRESS_LENGTH,
    MAX_COMMENT_LENGTH,
    validate_address,
    validate_comment,
    validate_detour_factor,
    validate_parcel_size,
    validate_type_params,
)


def test_valid_parcel_passes() -> None:
    validate_parcel_size(ParcelSize(1.2, 30, 20, 10))


@pytest.mark.parametrize(
    ("size", "fragment"),
    [
        (ParcelSize(0, 10, 10, 10), "Вага"),
        (ParcelSize(1, -5, 10, 10), "Довжина"),
        (ParcelSize(1, 10, 0, 10), "Ширина"),
        (ParcelSize(1, 10, 10, math.nan), "Висота"),
        (ParcelSize(math.inf, 10, 10, 10), "Вага"),
        (ParcelSize(5000, 10, 10, 10), "Вага"),
    ],
)
def test_invalid_size_is_rejected_with_ukrainian_message(size: ParcelSize, fragment: str) -> None:
    with pytest.raises(ValidationError, match=fragment):
        validate_parcel_size(size)


def test_address_is_trimmed() -> None:
    assert validate_address("  вул. Хрещатик, 22 ") == "вул. Хрещатик, 22"


def test_empty_address_is_rejected() -> None:
    with pytest.raises(ValidationError):
        validate_address("   ")


def test_address_length_limit() -> None:
    validate_address("а" * MAX_ADDRESS_LENGTH)
    with pytest.raises(ValidationError):
        validate_address("а" * (MAX_ADDRESS_LENGTH + 1))


def test_comment_length_limit() -> None:
    validate_comment(None)
    validate_comment("а" * MAX_COMMENT_LENGTH)
    with pytest.raises(ValidationError):
        validate_comment("а" * (MAX_COMMENT_LENGTH + 1))


def test_type_params_must_be_positive() -> None:
    validate_type_params({"speed_kmh": 5, "load_minutes": 5})
    with pytest.raises(ValidationError, match="speed_kmh"):
        validate_type_params({"speed_kmh": 0})


@pytest.mark.parametrize("value", [1.0, 1.2, 3.0])
def test_detour_factor_in_range_passes(value: float) -> None:
    validate_detour_factor(value)


@pytest.mark.parametrize("value", [0, 0.99, 3.01, math.nan, math.inf])
def test_detour_factor_out_of_range_is_rejected(value: float) -> None:
    with pytest.raises(ValidationError, match="від 1 до 3"):
        validate_detour_factor(value)
