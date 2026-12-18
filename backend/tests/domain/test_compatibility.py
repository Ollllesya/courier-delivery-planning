from app.domain.compatibility import compatible_kinds, fits_trip_capacity, fits_type
from app.domain.models import CourierKind, ParcelSize, TripCapacity, TypeLimits

WALK = TypeLimits(5, 40, 30, 30)
BIKE = TypeLimits(10, 60, 40, 40)
CAR = TypeLimits(50, 120, 80, 60)
LIMITS = {CourierKind.WALK: WALK, CourierKind.BIKE: BIKE, CourierKind.CAR: CAR}


def test_small_parcel_fits_everyone() -> None:
    parcel = ParcelSize(1.2, 30, 20, 10)
    assert compatible_kinds(parcel, LIMITS) == [CourierKind.WALK, CourierKind.BIKE, CourierKind.CAR]


def test_weight_limit_is_inclusive() -> None:
    assert fits_type(ParcelSize(5, 10, 10, 10), WALK)
    assert not fits_type(ParcelSize(5.01, 10, 10, 10), WALK)


def test_parcel_can_be_rotated() -> None:
    assert fits_type(ParcelSize(1, 30, 40, 30), WALK)
    assert fits_type(ParcelSize(1, 30, 30, 40), WALK)


def test_rotation_does_not_allow_two_dimensions_above_limit() -> None:
    assert not fits_type(ParcelSize(1, 50, 50, 10), WALK)


def test_oversized_parcel_fits_no_type() -> None:
    assert compatible_kinds(ParcelSize(5, 150, 40, 40), LIMITS) == []


def test_heavy_parcel_only_for_car() -> None:
    assert compatible_kinds(ParcelSize(30, 50, 40, 40), LIMITS) == [CourierKind.CAR]


def test_kinds_without_limits_are_skipped() -> None:
    assert compatible_kinds(ParcelSize(1, 10, 10, 10), {CourierKind.CAR: CAR}) == [CourierKind.CAR]


def test_volume_in_liters() -> None:
    assert ParcelSize(1, 30, 20, 10).volume_l == 6.0


def test_trip_capacity_checks_weight_and_volume() -> None:
    capacity = TripCapacity(max_weight_kg=10, max_volume_l=40)
    assert fits_trip_capacity(ParcelSize(10, 40, 30, 30), capacity)
    assert not fits_trip_capacity(ParcelSize(10.1, 10, 10, 10), capacity)
    assert not fits_trip_capacity(ParcelSize(1, 40, 40, 30), capacity)
