import json

import pytest

from app.integrations.geocoding.mock_geocoder import (
    ADDRESSES_FILE,
    KYIV_LAT_RANGE,
    KYIV_LNG_RANGE,
    MockGeocoder,
    normalize_address,
)

GEOCODER = MockGeocoder()


def _known() -> dict:
    return json.loads(ADDRESSES_FILE.read_text(encoding="utf-8"))["addresses"][0]


def test_known_address_returns_file_coordinates_in_any_spelling() -> None:
    known = _known()
    for spelling in ("вул. Хрещатик, 1", "вулиця Хрещатик 1", "ВУЛ.ХРЕЩАТИК,   1", "Хрещатик, 1"):
        point = GEOCODER.geocode(spelling, "Київ")
        assert point is not None
        assert (point.lat, point.lng) == (known["lat"], known["lng"]), spelling


def test_avenue_spelling_variants_match() -> None:
    a = GEOCODER.geocode("просп. Перемоги, 1", "Київ")
    b = GEOCODER.geocode("проспект Перемоги 1", "Київ")
    assert a is not None
    assert a == b


def test_unknown_house_on_known_street_is_interpolated_between_neighbours() -> None:
    before = GEOCODER.geocode("вул. Хрещатик, 21", "Київ")
    after = GEOCODER.geocode("вул. Хрещатик, 26", "Київ")
    middle = GEOCODER.geocode("вул. Хрещатик, 22", "Київ")
    assert before is not None
    assert after is not None
    assert middle is not None
    assert min(before.lat, after.lat) <= middle.lat <= max(before.lat, after.lat)
    assert min(before.lng, after.lng) <= middle.lng <= max(before.lng, after.lng)
    assert middle not in (before, after)


def test_house_number_beyond_street_range_uses_nearest_end() -> None:
    last = GEOCODER.geocode("вул. Хрещатик, 36", "Київ")
    assert GEOCODER.geocode("вул. Хрещатик, 99", "Київ") == last


def test_misspelled_street_is_not_guessed() -> None:
    typo = GEOCODER.geocode("вул. Сагайдачн, 4а", "Київ")
    real = GEOCODER.geocode("вул. Сагайдачного, 4", "Київ")
    assert typo is not None
    assert typo != real


def test_unknown_address_gets_stable_point_inside_kyiv() -> None:
    first = GEOCODER.geocode("вул. Вигадана, 77", "Київ")
    again = GEOCODER.geocode("ВУЛ. ВИГАДАНА,77", "Київ")
    assert first is not None
    assert first == again
    assert KYIV_LAT_RANGE[0] <= first.lat <= KYIV_LAT_RANGE[1]
    assert KYIV_LNG_RANGE[0] <= first.lng <= KYIV_LNG_RANGE[1]


def test_different_unknown_addresses_get_different_points() -> None:
    first = GEOCODER.geocode("вул. Вигадана, 77", "Київ")
    second = GEOCODER.geocode("вул. Вигадана, 78", "Київ")
    assert first != second


@pytest.mark.parametrize("address", ["вул. Хрещатик", "вул. Без номера", "Київ", "", "вул. 1"])
def test_no_house_number_or_too_short_is_not_recognized(address: str) -> None:
    assert GEOCODER.geocode(address, "Київ") is None


def test_house_number_with_letter_is_kept_together() -> None:
    assert normalize_address("вул. Сагайдачного, 4 а") == normalize_address("вул. Сагайдачного, 4а")


def test_all_addresses_in_file_are_in_kyiv_and_unique() -> None:
    items = json.loads(ADDRESSES_FILE.read_text(encoding="utf-8"))["addresses"]
    assert len(items) >= 150
    assert len({normalize_address(i["address"]) for i in items}) == len(items)
    assert all(50.34 < i["lat"] < 50.55 and 30.30 < i["lng"] < 30.75 for i in items)
