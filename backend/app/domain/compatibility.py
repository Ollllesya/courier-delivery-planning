from collections.abc import Mapping

from app.domain.models import (
    COURIER_KINDS_ASCENDING,
    CourierKind,
    ParcelSize,
    TripCapacity,
    TypeLimits,
)


def fits_type(parcel: ParcelSize, limits: TypeLimits) -> bool:
    if parcel.weight_kg > limits.max_parcel_weight_kg:
        return False
    parcel_dims = sorted((parcel.length_cm, parcel.width_cm, parcel.height_cm), reverse=True)
    limit_dims = sorted(
        (limits.max_parcel_length_cm, limits.max_parcel_width_cm, limits.max_parcel_height_cm),
        reverse=True,
    )
    return all(p <= m for p, m in zip(parcel_dims, limit_dims, strict=True))


def fits_trip_capacity(parcel: ParcelSize, capacity: TripCapacity) -> bool:
    return parcel.weight_kg <= capacity.max_weight_kg and parcel.volume_l <= capacity.max_volume_l


def compatible_kinds(
    parcel: ParcelSize, limits_by_kind: Mapping[CourierKind, TypeLimits]
) -> list[CourierKind]:
    return [
        kind
        for kind in COURIER_KINDS_ASCENDING
        if kind in limits_by_kind and fits_type(parcel, limits_by_kind[kind])
    ]
