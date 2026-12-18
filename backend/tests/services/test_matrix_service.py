import datetime as dt
import threading
import time

import pytest

from app.config import get_settings
from app.services import matrix_service
from app.services.matrix_service import MatrixPrecomputer

D1 = dt.date(2026, 12, 3)
D2 = dt.date(2026, 12, 4)


class Recorder:
    def __init__(self) -> None:
        self.dates: list[dt.date] = []
        self.lock = threading.Lock()

    def __call__(self, date: dt.date) -> None:
        with self.lock:
            self.dates.append(date)


def make(job, delay: float = 0.15, expand=lambda: []) -> MatrixPrecomputer:
    precomputer = MatrixPrecomputer(job, delay, expand)
    return precomputer


def test_many_changes_of_one_date_make_a_single_job() -> None:
    job = Recorder()
    worker = make(job)
    for _ in range(300):
        worker.schedule(D1)
    assert worker.wait_idle(5)
    assert job.dates == [D1]
    worker.stop()


def test_each_new_change_postpones_the_job() -> None:
    job = Recorder()
    worker = make(job, delay=0.3)
    started = time.monotonic()
    for _ in range(4):
        worker.schedule(D1)
        time.sleep(0.1)
    assert job.dates == []
    assert worker.wait_idle(5)
    assert time.monotonic() - started >= 0.6
    assert job.dates == [D1]
    worker.stop()


def test_different_dates_are_separate_jobs() -> None:
    job = Recorder()
    worker = make(job)
    worker.schedule(D1)
    worker.schedule(D2)
    worker.schedule(D1)
    assert worker.wait_idle(5)
    assert sorted(job.dates) == [D1, D2]
    worker.stop()


def test_schedule_all_runs_the_job_for_every_upcoming_date() -> None:
    job = Recorder()
    worker = make(job, expand=lambda: [D1, D2])
    worker.schedule_all()
    assert worker.wait_idle(5)
    assert job.dates == [D1, D2]
    worker.stop()


def test_plan_waits_for_the_running_job_of_the_same_date_only() -> None:
    started, release = threading.Event(), threading.Event()

    def slow(date: dt.date) -> None:
        started.set()
        release.wait(5)

    worker = make(slow, delay=0.0)
    worker.schedule(D1)
    assert started.wait(5)
    assert worker.wait_if_running(D2, timeout=1) < 0.05

    waited: list[float] = []
    thread = threading.Thread(target=lambda: waited.append(worker.wait_if_running(D1, timeout=5)))
    thread.start()
    time.sleep(0.3)
    assert thread.is_alive()
    release.set()
    thread.join(5)
    assert not thread.is_alive()
    assert waited[0] >= 0.25
    worker.stop()


def test_wait_does_not_block_when_nothing_is_running() -> None:
    worker = make(Recorder())
    assert worker.wait_if_running(D1) < 0.05


def test_failing_job_is_logged_and_the_worker_keeps_working() -> None:
    calls: list[dt.date] = []

    def flaky(date: dt.date) -> None:
        calls.append(date)
        if len(calls) == 1:
            raise RuntimeError("база недоступна")

    worker = make(flaky, delay=0.0)
    worker.schedule(D1)
    assert worker.wait_idle(5)
    worker.schedule(D2)
    assert worker.wait_idle(5)
    assert calls == [D1, D2]
    worker.stop()


def test_nothing_is_scheduled_when_precompute_is_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden() -> None:
        raise AssertionError("фонового працівника не мало бути створено")

    monkeypatch.setattr(matrix_service, "get_precomputer", forbidden)
    assert get_settings().matrix_precompute is False
    matrix_service.schedule(D1)
    matrix_service.schedule_all()
    matrix_service.schedule_startup()
    assert matrix_service.wait_if_running(D1) == 0.0


def test_enabled_only_for_osm_with_precompute_on(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "matrix_precompute", True)
    monkeypatch.setattr(settings, "travel_time", "haversine")
    assert matrix_service.enabled() is False
    monkeypatch.setattr(settings, "travel_time", "osm")
    assert matrix_service.enabled() is True
