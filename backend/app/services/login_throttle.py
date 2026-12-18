import time
from collections.abc import Callable

from app.domain.errors import RateLimitError

MAX_FAILED_ATTEMPTS = 5
LOCK_SECONDS = 60.0


class LoginThrottle:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._failures: dict[str, int] = {}
        self._locked_until: dict[str, float] = {}

    def check(self, key: str) -> None:
        until = self._locked_until.get(key)
        if until is None:
            return
        remaining = until - self._clock()
        if remaining <= 0:
            self.reset(key)
            return
        raise RateLimitError(
            f"Забагато невдалих спроб. Спробуйте знову через {int(remaining) + 1} с"
        )

    def record_failure(self, key: str) -> None:
        count = self._failures.get(key, 0) + 1
        self._failures[key] = count
        if count >= MAX_FAILED_ATTEMPTS:
            self._locked_until[key] = self._clock() + LOCK_SECONDS

    def reset(self, key: str) -> None:
        self._failures.pop(key, None)
        self._locked_until.pop(key, None)


login_throttle = LoginThrottle()
