"""Per-hotel token bucket.

Each hotel gets its own bucket, so one noisy hotel is throttled without slowing the
other 599 (drill 02). State is per pod: with N replicas a hotel's effective limit is
about N x rate. That trade-off is written up in docs/adr/0004-per-pod-rate-limiting.md.
"""

import threading
import time
from collections.abc import Callable


class TokenBucketLimiter:
    def __init__(self, rate: float, burst: int, clock: Callable[[], float] = time.monotonic):
        if rate <= 0 or burst < 1:
            raise ValueError("rate must be > 0 and burst >= 1")
        self._rate = rate
        self._burst = float(burst)
        self._clock = clock
        self._lock = threading.Lock()
        self._buckets: dict[str, tuple[float, float]] = {}

    def allow(self, key: str) -> bool:
        now = self._clock()
        with self._lock:
            tokens, last = self._buckets.get(key, (self._burst, now))
            tokens = min(self._burst, tokens + (now - last) * self._rate)
            allowed = tokens >= 1.0
            if allowed:
                tokens -= 1.0
            self._buckets[key] = (tokens, now)
            return allowed
