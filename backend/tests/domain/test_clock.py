import datetime as dt

from app.domain.clock import today_in


def test_today_uses_kyiv_timezone_not_utc() -> None:
    moment = dt.datetime(2026, 11, 10, 22, 30, tzinfo=dt.UTC)
    assert today_in("Europe/Kyiv", moment) == dt.date(2026, 11, 11)
    assert today_in("UTC", moment) == dt.date(2026, 11, 10)


def test_summer_time_offset() -> None:
    moment = dt.datetime(2026, 7, 10, 21, 30, tzinfo=dt.UTC)
    assert today_in("Europe/Kyiv", moment) == dt.date(2026, 7, 11)
