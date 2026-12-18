from collections.abc import Iterator

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.db.session import get_db
from app.main import app


class _WorkingSession:
    def execute(self, *_args: object) -> None:
        return None


class _BrokenSession:
    def execute(self, *_args: object) -> None:
        raise OperationalError("SELECT 1", {}, Exception("немає зв'язку"))


def _client_with(session: object) -> TestClient:
    def override() -> Iterator[object]:
        yield session

    app.dependency_overrides[get_db] = override
    return TestClient(app)


def test_health_ok() -> None:
    response = _client_with(_WorkingSession()).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
    app.dependency_overrides.clear()


def test_health_database_down() -> None:
    response = _client_with(_BrokenSession()).get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "error"}
    app.dependency_overrides.clear()
