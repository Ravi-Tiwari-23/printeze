from collections import defaultdict, deque
from threading import Lock
from time import monotonic


class FixedWindowLimiter:
    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def blocked(self, key: str) -> bool:
        with self._lock:
            self._prune(key)
            return len(self._attempts[key]) >= self.limit

    def record_failure(self, key: str) -> None:
        with self._lock:
            self._prune(key)
            self._attempts[key].append(monotonic())

    def clear_key(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._attempts.clear()

    def _prune(self, key: str) -> None:
        cutoff = monotonic() - self.window_seconds
        attempts = self._attempts[key]
        while attempts and attempts[0] < cutoff:
            attempts.popleft()


login_limiter = FixedWindowLimiter(limit=5, window_seconds=300)
