import math
from collections.abc import Mapping

from app.domain.errors import ValidationError
from app.domain.models import ParcelSize

MAX_ADDRESS_LENGTH = 200
MAX_COMMENT_LENGTH = 200
MAX_CITY_LENGTH = 80
MAX_PARCEL_WEIGHT_KG = 1000.0
MAX_PARCEL_DIMENSION_CM = 1000.0
MAX_COST = 1_000_000.0
COST_DECIMALS = 2
MIN_DETOUR_FACTOR = 1.0
MAX_DETOUR_FACTOR = 3.0


def validate_positive_number(name: str, value: float, upper: float) -> None:
    if not math.isfinite(value):
        raise ValidationError(f"{name} має бути числом")
    if value <= 0:
        raise ValidationError(f"{name} має бути більшою за нуль")
    if value > upper:
        raise ValidationError(f"{name} не може перевищувати {upper:g}")


def validate_address(address: str) -> str:
    cleaned = address.strip()
    if not cleaned:
        raise ValidationError("Адреса не може бути порожньою")
    if len(cleaned) > MAX_ADDRESS_LENGTH:
        raise ValidationError(f"Адреса не може бути довшою за {MAX_ADDRESS_LENGTH} символів")
    return cleaned


def validate_parcel_size(size: ParcelSize) -> None:
    validate_positive_number("Вага", size.weight_kg, MAX_PARCEL_WEIGHT_KG)
    validate_positive_number("Довжина", size.length_cm, MAX_PARCEL_DIMENSION_CM)
    validate_positive_number("Ширина", size.width_cm, MAX_PARCEL_DIMENSION_CM)
    validate_positive_number("Висота", size.height_cm, MAX_PARCEL_DIMENSION_CM)


def validate_comment(comment: str | None) -> None:
    if comment is not None and len(comment) > MAX_COMMENT_LENGTH:
        raise ValidationError(f"Коментар не може бути довшим за {MAX_COMMENT_LENGTH} символів")


def validate_type_params(params: Mapping[str, float]) -> None:
    for name, value in params.items():
        if not math.isfinite(value) or value <= 0:
            raise ValidationError(f"Параметр «{name}» має бути більшим за нуль")


def validate_cost(name: str, value: float) -> None:
    if not math.isfinite(value) or value < 0:
        raise ValidationError(f"Параметр «{name}» не може бути від'ємним")
    if value > MAX_COST:
        raise ValidationError(f"Параметр «{name}» не може перевищувати {MAX_COST:,.0f}")
    scaled = value * 10**COST_DECIMALS
    if abs(scaled - round(scaled)) > 1e-6:
        raise ValidationError(f"Параметр «{name}» може мати не більше двох знаків після коми")


def validate_detour_factor(value: float) -> None:
    if not math.isfinite(value) or not MIN_DETOUR_FACTOR <= value <= MAX_DETOUR_FACTOR:
        low, high = f"{MIN_DETOUR_FACTOR:g}", f"{MAX_DETOUR_FACTOR:g}"
        raise ValidationError(f"Коефіцієнт звивистості доріг має бути від {low} до {high}")


def validate_city(city: str) -> str:
    cleaned = city.strip()
    if not cleaned or len(cleaned) > MAX_CITY_LENGTH:
        raise ValidationError(f"Місто має містити від 1 до {MAX_CITY_LENGTH} символів")
    return cleaned
