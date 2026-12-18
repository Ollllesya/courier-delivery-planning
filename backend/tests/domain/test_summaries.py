from app.domain.models import CourierKind, ParcelBrief, ParcelStatus, Priority
from app.domain.summaries import count_by_kind, shortage_or_none, summarize_parcels


def test_parcels_summary_counts_every_status() -> None:
    parcels = [
        ParcelBrief(ParcelStatus.NEW, Priority.HIGH),
        ParcelBrief(ParcelStatus.NEW, Priority.MEDIUM),
        ParcelBrief(ParcelStatus.DELIVERED, Priority.HIGH),
    ]
    summary = summarize_parcels(parcels)
    assert summary.total == 3
    assert summary.high_priority == 2
    assert dict(summary.by_status) == {
        ParcelStatus.NEW: 2,
        ParcelStatus.ASSIGNED: 0,
        ParcelStatus.DELIVERED: 1,
        ParcelStatus.FAILED: 0,
    }


def test_empty_summary() -> None:
    assert summarize_parcels([]).total == 0


def test_count_by_kind_includes_zeros() -> None:
    result = count_by_kind([CourierKind.CAR, CourierKind.CAR, CourierKind.BIKE])
    assert result == {CourierKind.WALK: 0, CourierKind.BIKE: 1, CourierKind.CAR: 2}


def test_no_shortage_is_none() -> None:
    assert shortage_or_none({}) is None
    assert shortage_or_none({CourierKind.BIKE: 0}) is None


def test_shortage_is_full_dict() -> None:
    result = shortage_or_none({CourierKind.BIKE: 2})
    assert result == {CourierKind.WALK: 0, CourierKind.BIKE: 2, CourierKind.CAR: 0}
