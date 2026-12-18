import math

from app.domain.models import CourierKind
from app.planning.packing import first_fit, pack_decreasing
from app.planning.travel_time import HaversineTravelTime, TravelProfile, haversine_km
from tests.planning.helpers import BIKE, CAR, DEPOT, WALK, point


def test_each_type_uses_its_own_speed_and_detour_factor() -> None:
    a, b = DEPOT, point(1.0)
    km = haversine_km(a, b)
    provider = HaversineTravelTime(
        {WALK: TravelProfile(5, 1.2), BIKE: TravelProfile(15, 1.25), CAR: TravelProfile(25, 1.4)}
    )
    for kind, speed, detour in ((WALK, 5, 1.2), (BIKE, 15, 1.25), (CAR, 25, 1.4)):
        minutes = provider.matrix(kind, [a], [b])[0][0]
        assert math.isclose(minutes, km * detour / speed * 60)
    walk, bike, car = (provider.matrix(k, [a], [b])[0][0] for k in (WALK, BIKE, CAR))
    assert walk > bike > car


def test_ffd_packs_by_decreasing_duration() -> None:
    bins, left = pack_decreasing([3, 5, 3, 4, 1], capacity=8)
    assert left == []
    assert sorted(sorted(b) for b in bins) == [[0, 1], [2, 3, 4]] or len(bins) == 2
    assert all(sum([3, 5, 3, 4, 1][i] for i in b) <= 8 for b in bins)
    assert bins[0][0] == 1


def test_bounded_packing_reports_leftovers() -> None:
    bins, left = pack_decreasing([6, 6, 6], capacity=8, max_bins=2)
    assert len(bins) == 2
    assert left == [2]


def test_first_fit_reuses_free_space_before_opening_new_bin() -> None:
    loads = [5, 2]
    assert first_fit(loads, 3, 8) == 0
    assert first_fit(loads, 7, 8) == 2
    assert first_fit(loads, 7, 8, max_bins=3) is None
    assert loads == [8, 2, 7]


def test_kind_enum_order_is_walk_bike_car() -> None:
    assert list(CourierKind) == [WALK, BIKE, CAR]
