from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from app.domain.models import (
    COURIER_KINDS_ASCENDING,
    CourierKind,
    ParcelBrief,
    ParcelStatus,
    Priority,
)


@dataclass(frozen=True, slots=True)
class ParcelsSummary:
    total: int
    high_priority: int
    by_status: Mapping[ParcelStatus, int]


def summarize_parcels(parcels: Iterable[ParcelBrief]) -> ParcelsSummary:
    items = list(parcels)
    counts = Counter(p.status for p in items)
    return ParcelsSummary(
        total=len(items),
        high_priority=sum(1 for p in items if p.priority is Priority.HIGH),
        by_status={status: counts.get(status, 0) for status in ParcelStatus},
    )


def count_by_kind(kinds: Iterable[CourierKind]) -> dict[CourierKind, int]:
    counts = Counter(kinds)
    return {kind: counts.get(kind, 0) for kind in COURIER_KINDS_ASCENDING}


def shortage_or_none(shortage: Mapping[CourierKind, int]) -> dict[CourierKind, int] | None:
    full = {kind: max(shortage.get(kind, 0), 0) for kind in COURIER_KINDS_ASCENDING}
    return full if any(full.values()) else None
