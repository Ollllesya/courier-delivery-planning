import os

os.environ["JWT_SECRET"] = "test-secret-not-for-production-use"
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://test:test@127.0.0.1:5432/test")
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["TRAVEL_TIME"] = "haversine"
os.environ["MATRIX_PRECOMPUTE"] = "false"
os.environ["PLAN_TIME_LIMIT_S"] = "0.3"
os.environ["PLAN_TIME_LIMIT_LARGE_S"] = "0.5"
from collections.abc import Iterator

import pytest
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from alembic import command
from app.config import get_settings


def _test_url() -> str:
    url = get_settings().test_database_url
    assert url, "У .env не задано TEST_DATABASE_URL"
    assert url.rsplit("/", 1)[-1] == "marshrut_test", "Тести дозволено лише на базі marshrut_test"
    return url


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    url = _test_url()
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    engine = create_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    connection = engine.connect()
    transaction = connection.begin()
    with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
        yield db
    transaction.rollback()
    connection.close()
