import datetime as dt
from zoneinfo import ZoneInfo


def today_in(timezone: str, now: dt.datetime | None = None) -> dt.date:
    moment = now or dt.datetime.now(dt.UTC)
    return moment.astimezone(ZoneInfo(timezone)).date()
