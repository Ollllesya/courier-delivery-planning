from functools import lru_cache
from typing import Annotated, Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    test_database_url: str | None = None
    jwt_secret: str = Field(min_length=16)
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    bcrypt_rounds: int = Field(default=12, ge=4, le=15)
    timezone: str = "Europe/Kyiv"
    planner: str = "alns"
    plan_time_limit_s: float = Field(default=3.0, gt=0)
    plan_time_limit_large_s: float = Field(default=5.0, gt=0)
    plan_large_threshold: int = Field(default=500, ge=1)
    plan_seed: int = 0
    geocoder: str = "mock"
    travel_time: str = "osm"
    osm_graph_dir: str = "data/osm"
    osm_max_snap_m: float = Field(default=1000.0, gt=0)
    matrix_precompute: bool = True
    matrix_precompute_delay_s: float = Field(default=2.0, ge=0)
    matrix_cache_size: int = Field(default=6, ge=1)
    google_maps_api_key: str | None = None
    geocode_max_distance_km: float = Field(default=15.0, gt=0)
    geocode_daily_limit: int = Field(default=300, ge=1)
    geocode_cache_ttl_days: int = Field(default=30, ge=1)
    geocode_cache_not_found_ttl_days: int = Field(default=7, ge=1)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("cors_origins", mode="after")
    @classmethod
    def add_loopback_twins(cls, value: list[str]) -> list[str]:
        result = list(value)
        for origin in value:
            for here, twin in (("//localhost", "//127.0.0.1"), ("//127.0.0.1", "//localhost")):
                candidate = origin.replace(here, twin, 1)
                if here in origin and candidate not in result:
                    result.append(candidate)
        return result

    @field_validator("timezone")
    @classmethod
    def known_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ValueError(f"Невідомий часовий пояс: {value}") from error
        return value

    @field_validator("google_maps_api_key", "test_database_url", mode="before")
    @classmethod
    def empty_to_none(cls, value: Any) -> Any:
        return value or None


@lru_cache
def get_settings() -> Settings:
    return Settings()
