import threading
from collections import OrderedDict


class AttemptTracker:
    """Pub/Sub only reports delivery_attempt when a dead-letter policy is set, and the
    emulator never does. Fall back to counting redeliveries in memory (bounded)."""

    def __init__(self, cap: int = 10_000) -> None:
        self._seen: OrderedDict[str, int] = OrderedDict()
        self._cap = cap
        self._lock = threading.Lock()

    def attempt(self, message_id: str, reported: int | None) -> int:
        if reported:
            return reported
        with self._lock:
            n = self._seen.pop(message_id, 0) + 1
            self._seen[message_id] = n
            while len(self._seen) > self._cap:
                self._seen.popitem(last=False)
            return n

    def forget(self, message_id: str) -> None:
        with self._lock:
            self._seen.pop(message_id, None)
