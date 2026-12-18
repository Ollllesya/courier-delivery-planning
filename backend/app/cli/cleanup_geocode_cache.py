from app.services.geocode_cache_service import cleanup_geocode_cache


def main() -> None:
    removed = cleanup_geocode_cache()
    print(f"Видалено прострочених записів кешу геокодера: {removed}")


if __name__ == "__main__":
    main()
