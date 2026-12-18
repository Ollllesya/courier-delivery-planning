import argparse
import logging

from app.db.session import get_session_factory
from app.integrations.routing.osm_graph import GRAPH_DIST_M, download_graphs, graph_dir
from app.repositories.plan_repository import get_configured_depot

logger = logging.getLogger(__name__)


def _current_depot_point() -> tuple[float, float] | None:
    with get_session_factory()() as db:
        depot = get_configured_depot(db)
    return (depot.lat, depot.lng) if depot else None


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Завантажити графи доріг з OpenStreetMap")
    parser.add_argument("--lat", type=float, help="широта центру (за замовчуванням — центр з бази)")
    parser.add_argument("--lng", type=float, help="довгота центру")
    parser.add_argument("--dist", type=float, default=GRAPH_DIST_M, help="півсторона квадрата, м")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if args.lat is None or args.lng is None:
        point = _current_depot_point()
        if point is None:
            parser.error("У базі немає сортувального центру: задайте --lat і --lng")
        args.lat, args.lng = point
    print(f"Завантаження графів для центру {args.lat:.5f}, {args.lng:.5f} (±{args.dist:.0f} м)…")
    print("Це читання з OpenStreetMap, може тривати кілька хвилин.")
    meta = download_graphs(args.lat, args.lng, args.dist)
    print(f"Готово: {graph_dir()} (завантажено {meta.downloaded_at})")


if __name__ == "__main__":
    main()
