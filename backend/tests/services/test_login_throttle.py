import pytest

from app.domain.errors import RateLimitError
from app.services.login_throttle import LOCK_SECONDS, MAX_FAILED_ATTEMPTS, LoginThrottle


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_locks_after_max_failures_and_unlocks_after_pause() -> None:
    clock = FakeClock()
    throttle = LoginThrottle(clock)
    for _ in range(MAX_FAILED_ATTEMPTS - 1):
        throttle.record_failure("a")
    throttle.check("a")
    throttle.record_failure("a")
    with pytest.raises(RateLimitError):
        throttle.check("a")
    clock.now += LOCK_SECONDS + 1
    throttle.check("a")


def test_other_logins_are_not_affected() -> None:
    throttle = LoginThrottle(FakeClock())
    for _ in range(MAX_FAILED_ATTEMPTS):
        throttle.record_failure("a")
    throttle.check("b")


def test_success_resets_counter() -> None:
    throttle = LoginThrottle(FakeClock())
    for _ in range(MAX_FAILED_ATTEMPTS - 1):
        throttle.record_failure("a")
    throttle.reset("a")
    throttle.record_failure("a")
    throttle.check("a")
