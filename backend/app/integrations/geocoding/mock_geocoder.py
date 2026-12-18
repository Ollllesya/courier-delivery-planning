import hashlib
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.domain.models import Coordinate

ADDRESSES_FILE = Path(__file__).resolve().parents[2] / "seed" / "kyiv_addresses.json"
MIN_ADDRESS_LENGTH = 8
KYIV_LAT_RANGE = (50.36, 50.52)
KYIV_LNG_RANGE = (30.38, 30.68)
HASH_PRECISION = 2**32

_STREET_TYPES = {
    "вул", "вулиця", "просп", "проспект", "пр", "пр-т", "бул", "бульвар", "пров", "провулок",
    "пл", "площа", "наб", "набережна", "шосе", "узвіз", "м", "місто", "київ",
}
_HOUSE_NUMBER = re.compile(r"\d+")


def normalize_address(address: str) -> str:
    text = address.casefold().replace("’", "'").replace("ʼ", "'")
    text = re.sub(r"[.,;]", " ", text)
    tokens = [token for token in text.split() if token not in _STREET_TYPES]
    joined = " ".join(tokens)
    return re.sub(r"(\d)\s+([а-яіїєґa-z])\b", r"\1\2", joined)


_STREET_AND_NUMBER = re.compile(r"^(?P<street>.+?)\s+(?P<number>\d+)(?P<rest>\S*)$")


@dataclass(frozen=True, slots=True)
class _KnownAddresses:
    exact: dict[str, Coordinate]
    by_street: dict[str, list[tuple[int, Coordinate]]]


def _split_street_number(key: str) -> tuple[str, int] | None:
    match = _STREET_AND_NUMBER.match(key)
    return (match["street"], int(match["number"])) if match else None


@lru_cache
def _load_known_addresses() -> _KnownAddresses:
    raw = json.loads(ADDRESSES_FILE.read_text(encoding="utf-8"))
    exact: dict[str, Coordinate] = {}
    by_street: dict[str, list[tuple[int, Coordinate]]] = {}
    for item in raw["addresses"]:
        key = normalize_address(item["address"])
        point = Coordinate(item["lat"], item["lng"])
        exact[key] = point
        parts = _split_street_number(key)
        if parts:
            by_street.setdefault(parts[0], []).append((parts[1], point))
    return _KnownAddresses(exact, {s: sorted(v, key=lambda x: x[0]) for s, v in by_street.items()})


def _interpolate(points: list[tuple[int, Coordinate]], number: int) -> Coordinate:
    if number <= points[0][0]:
        return points[0][1]
    for (low_n, low), (high_n, high) in zip(points, points[1:], strict=False):
        if low_n <= number <= high_n:
            share = (number - low_n) / (high_n - low_n) if high_n != low_n else 0.0
            return Coordinate(
                round(low.lat + share * (high.lat - low.lat), 6),
                round(low.lng + share * (high.lng - low.lng), 6),
            )
    return points[-1][1]


def _point_from_hash(key: str) -> Coordinate:
    digest = hashlib.sha256(key.encode()).digest()
    lat_share = int.from_bytes(digest[:4], "big") / HASH_PRECISION
    lng_share = int.from_bytes(digest[4:8], "big") / HASH_PRECISION
    lat = KYIV_LAT_RANGE[0] + lat_share * (KYIV_LAT_RANGE[1] - KYIV_LAT_RANGE[0])
    lng = KYIV_LNG_RANGE[0] + lng_share * (KYIV_LNG_RANGE[1] - KYIV_LNG_RANGE[0])
    return Coordinate(round(lat, 6), round(lng, 6))


class MockGeocoder:
    def geocode(self, address: str, city: str) -> Coordinate | None:
        cleaned = address.strip()
        if len(cleaned) < MIN_ADDRESS_LENGTH or not _HOUSE_NUMBER.search(cleaned):
            return None
        key = normalize_address(cleaned)
        known = _load_known_addresses()
        if key in known.exact:
            return known.exact[key]
        parts = _split_street_number(key)
        if parts and parts[0] in known.by_street:
            return _interpolate(known.by_street[parts[0]], parts[1])
        return _point_from_hash(key)
