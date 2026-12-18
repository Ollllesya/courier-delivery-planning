from app.config import Settings


def test_cors_origins_include_loopback_twins() -> None:
    settings = Settings(
        database_url="postgresql+psycopg://x:y@127.0.0.1/z",
        jwt_secret="x" * 20,
        cors_origins="http://localhost:5173",
    )
    assert settings.cors_origins == ["http://localhost:5173", "http://127.0.0.1:5173"]
