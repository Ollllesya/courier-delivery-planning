import pytest

from app.planning.alns_planner import AlnsPlanner
from app.planning.factory import get_planner


def test_alns_is_selected_by_name() -> None:
    planner = get_planner("alns")
    assert isinstance(planner, AlnsPlanner)
    assert planner.name == "alns-v1"


def test_alns_is_the_only_planner_and_default() -> None:
    from app.config import Settings

    assert Settings.model_fields["planner"].default == "alns"


def test_unknown_planner_name_gives_clear_error() -> None:
    with pytest.raises(ValueError, match="Доступні: alns"):
        get_planner("k5")
