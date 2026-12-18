from collections.abc import Callable

from app.planning.alns_planner import AlnsPlanner
from app.planning.interface import Planner

_PLANNERS: dict[str, Callable[[], Planner]] = {
    "alns": AlnsPlanner,
}


def get_planner(name: str) -> Planner:
    try:
        return _PLANNERS[name]()
    except KeyError:
        known = ", ".join(sorted(_PLANNERS))
        raise ValueError(f"Невідомий планувальник «{name}». Доступні: {known}") from None
