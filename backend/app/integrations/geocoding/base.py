from dataclasses import dataclass
from typing import Protocol

from app.domain.errors import ConflictError
from app.domain.models import Coordinate


class GeocodingUnavailable(ConflictError):

    code = "geocodingUnavailable"


@dataclass(frozen=True, slots=True)
class GeocodeResult:
    coordinate: Coordinate | None
    approximate: bool = False
    imprecise: bool = False


class Geocoder(Protocol):
    def geocode(self, address: str, city: str) -> Coordinate | None: ...


def lookup(geocoder: Geocoder, address: str, city: str, bounded: bool = True) -> GeocodeResult:
    detailed = getattr(geocoder, "geocode_detailed", None)
    if detailed is not None:
        result: GeocodeResult = detailed(address, city, bounded=bounded)
        return result
    return GeocodeResult(geocoder.geocode(address, city))
