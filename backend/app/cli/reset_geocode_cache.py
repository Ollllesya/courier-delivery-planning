from app.services.geocode_cache_service import reset_geocode_cache


def main() -> None:
    removed = reset_geocode_cache()
    print(f"Кеш геокодера скинуто: видалено записів — {removed}")


if __name__ == "__main__":
    main()
