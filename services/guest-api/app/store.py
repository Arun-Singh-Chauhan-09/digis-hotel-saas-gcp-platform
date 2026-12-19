"""Persistence. Every query is scoped by hotel_id: one hotel can never read another's rows."""

import threading
from datetime import UTC, datetime
from typing import Any, Protocol

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id          BIGSERIAL PRIMARY KEY,
    hotel_id    TEXT NOT NULL,
    guest_ref   TEXT NOT NULL,
    body        TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS messages_hotel_idx ON messages (hotel_id, created_at DESC);

CREATE TABLE IF NOT EXISTS bookings (
    hotel_id        TEXT NOT NULL,
    reservation_id  TEXT NOT NULL,
    guest_ref       TEXT NOT NULL,
    status          TEXT NOT NULL,
    check_in        DATE NOT NULL,
    check_out       DATE NOT NULL,
    version         INTEGER NOT NULL DEFAULT 1,
    source          TEXT NOT NULL DEFAULT 'api',
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (hotel_id, reservation_id)
);

CREATE TABLE IF NOT EXISTS pms_events (
    event_id     TEXT PRIMARY KEY,
    hotel_id     TEXT NOT NULL,
    event_type   TEXT NOT NULL,
    received_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""


class Store(Protocol):
    def add_message(self, hotel_id: str, guest_ref: str, body: str) -> dict[str, Any]: ...
    def list_messages(self, hotel_id: str, limit: int) -> list[dict[str, Any]]: ...
    def upsert_booking(self, hotel_id: str, booking: dict[str, Any]) -> dict[str, Any]: ...
    def list_bookings(self, hotel_id: str, limit: int) -> list[dict[str, Any]]: ...
    def record_event(self, event_id: str, hotel_id: str, event_type: str) -> bool: ...
    def forget_event(self, event_id: str) -> None: ...
    def ping(self) -> bool: ...
    def pool_stats(self) -> dict[str, int]: ...


class MemoryStore:
    """In-process store for unit tests. Same contract as PostgresStore."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._messages: list[dict[str, Any]] = []
        self._bookings: dict[tuple[str, str], dict[str, Any]] = {}
        self._events: set[str] = set()

    def add_message(self, hotel_id, guest_ref, body):
        with self._lock:
            row = {
                "id": len(self._messages) + 1,
                "hotel_id": hotel_id,
                "guest_ref": guest_ref,
                "body": body,
                "created_at": datetime.now(UTC).isoformat(),
            }
            self._messages.append(row)
            return row

    def list_messages(self, hotel_id, limit):
        with self._lock:
            rows = [m for m in self._messages if m["hotel_id"] == hotel_id]
            return list(reversed(rows))[:limit]

    def upsert_booking(self, hotel_id, booking):
        with self._lock:
            row = {**booking, "hotel_id": hotel_id}
            self._bookings[(hotel_id, booking["reservation_id"])] = row
            return row

    def list_bookings(self, hotel_id, limit):
        with self._lock:
            return [b for (h, _), b in self._bookings.items() if h == hotel_id][:limit]

    def record_event(self, event_id, hotel_id, event_type):
        with self._lock:
            if event_id in self._events:
                return False
            self._events.add(event_id)
            return True

    def forget_event(self, event_id):
        with self._lock:
            self._events.discard(event_id)

    def ping(self):
        return True

    def pool_stats(self):
        return {"pool_max": 0, "pool_in_use": 0, "requests_waiting": 0}


class PostgresStore:
    """psycopg 3 with a bounded pool.

    The pool size is deliberately small and fixed (DB_POOL_MAX). When it is exhausted a
    request waits at most DB_POOL_TIMEOUT_S and then fails fast with 503 instead of
    hanging (drill 04). The Helm chart refuses to render if replicas x pool size could
    exceed Postgres max_connections.
    """

    def __init__(self, dsn: str, max_size: int, timeout_s: float) -> None:
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool

        self._max = max_size
        self._pool = ConnectionPool(
            dsn,
            min_size=1,
            max_size=max_size,
            timeout=timeout_s,
            kwargs={"row_factory": dict_row, "autocommit": True},
            open=True,
        )
        with self._pool.connection() as conn:
            conn.execute(SCHEMA)

    def add_message(self, hotel_id, guest_ref, body):
        with self._pool.connection() as conn:
            return conn.execute(
                "INSERT INTO messages (hotel_id, guest_ref, body) VALUES (%s, %s, %s) "
                "RETURNING id, hotel_id, guest_ref, body, created_at",
                (hotel_id, guest_ref, body),
            ).fetchone()

    def list_messages(self, hotel_id, limit):
        with self._pool.connection() as conn:
            return conn.execute(
                "SELECT id, hotel_id, guest_ref, body, created_at FROM messages "
                "WHERE hotel_id = %s ORDER BY created_at DESC LIMIT %s",
                (hotel_id, limit),
            ).fetchall()

    def upsert_booking(self, hotel_id, booking):
        with self._pool.connection() as conn:
            return conn.execute(
                """
                INSERT INTO bookings (hotel_id, reservation_id, guest_ref, status,
                                      check_in, check_out, source)
                VALUES (%(hotel_id)s, %(reservation_id)s, %(guest_ref)s, %(status)s,
                        %(check_in)s, %(check_out)s, 'api')
                ON CONFLICT (hotel_id, reservation_id) DO UPDATE SET
                    guest_ref = EXCLUDED.guest_ref, status = EXCLUDED.status,
                    check_in = EXCLUDED.check_in, check_out = EXCLUDED.check_out,
                    version = bookings.version + 1, updated_at = now()
                RETURNING hotel_id, reservation_id, guest_ref, status, check_in,
                          check_out, version
                """,
                {**booking, "hotel_id": hotel_id},
            ).fetchone()

    def list_bookings(self, hotel_id, limit):
        with self._pool.connection() as conn:
            return conn.execute(
                "SELECT hotel_id, reservation_id, guest_ref, status, check_in, check_out, "
                "version FROM bookings WHERE hotel_id = %s ORDER BY updated_at DESC LIMIT %s",
                (hotel_id, limit),
            ).fetchall()

    def record_event(self, event_id, hotel_id, event_type):
        with self._pool.connection() as conn:
            cur = conn.execute(
                "INSERT INTO pms_events (event_id, hotel_id, event_type) VALUES (%s, %s, %s) "
                "ON CONFLICT (event_id) DO NOTHING",
                (event_id, hotel_id, event_type),
            )
            return cur.rowcount == 1

    def forget_event(self, event_id):
        with self._pool.connection() as conn:
            conn.execute("DELETE FROM pms_events WHERE event_id = %s", (event_id,))

    def ping(self):
        try:
            with self._pool.connection() as conn:
                conn.execute("SELECT 1")
            return True
        except Exception:  # noqa: BLE001 - readiness must never raise
            return False

    def pool_stats(self):
        s = self._pool.get_stats()
        in_use = s.get("pool_size", 0) - s.get("pool_available", 0)
        return {
            "pool_max": self._max,
            "pool_in_use": in_use,
            "requests_waiting": s.get("requests_waiting", 0),
        }
