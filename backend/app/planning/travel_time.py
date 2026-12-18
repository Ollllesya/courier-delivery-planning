import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from app.domain.models import Coordinate, CourierKind

EARTH_RADIUS_KM = 6371.0088
MINUTES_PER_HOUR = 60.0


class TravelTimeProvider(Protocol):

    def matrix(
        self,
        kind: CourierKind,
        origins: Sequence[Coordinate],
        destinations: Sequence[Coordinate],
    ) -> list[list[float]]: ...


@dataclass(frozen=True, slots=True)
class TravelProfile:
    speed_kmh: float
    detour_factor: float


def haversine_km(a: Coordinate, b: Coordinate) -> float:
    lat1, lat2 = math.radians(a.lat), math.radians(b.lat)
    d_lat = lat2 - lat1
    d_lng = math.radians(b.lng - a.lng)
    h = math.sin(d_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(d_lng / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


class HaversineTravelTime:
    def __init__(self, profiles: Mapping[CourierKind, TravelProfile]) -> None:
        self._profiles = profiles

    def matrix(
        self,
        kind: CourierKind,
        origins: Sequence[Coordinate],
        destinations: Sequence[Coordinate],
    ) -> list[list[float]]:
        profile = self._profiles[kind]
        minutes_per_km = profile.detour_factor / profile.speed_kmh * MINUTES_PER_HOUR
        return [[haversine_km(a, b) * minutes_per_km for b in destinations] for a in origins]
