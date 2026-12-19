from typing import Any

UPSERT = """
INSERT INTO bookings (hotel_id, reservation_id, guest_ref, status, check_in, check_out,
                      version, source, updated_at)
VALUES (%(hotel_id)s, %(reservation_id)s, %(guest_ref)s, %(status)s, %(check_in)s,
        %(check_out)s, %(version)s, 'pms', now())
ON CONFLICT (hotel_id, reservation_id) DO UPDATE SET
    guest_ref = EXCLUDED.guest_ref, status = EXCLUDED.status,
    check_in = EXCLUDED.check_in, check_out = EXCLUDED.check_out,
    version = EXCLUDED.version, source = 'pms', updated_at = now()
WHERE bookings.version < EXCLUDED.version
"""


class PostgresBookingStore:
    """The WHERE clause makes the upsert idempotent and order-safe: an old or repeated
    event can never overwrite newer data."""

    def __init__(self, dsn: str, max_size: int) -> None:
        from psycopg_pool import ConnectionPool

        self._pool = ConnectionPool(
            dsn, min_size=1, max_size=max_size, timeout=5, kwargs={"autocommit": True}
        )

    def apply_pms_reservation(
        self, hotel_id: str, reservation: dict[str, Any], version: int
    ) -> bool:
        params = {
            "hotel_id": hotel_id,
            "reservation_id": reservation["reservation_id"],
            "guest_ref": reservation["guest_ref"],
            "status": reservation["status"],
            "check_in": reservation["check_in"],
            "check_out": reservation["check_out"],
            "version": version,
        }
        with self._pool.connection() as conn:
            return conn.execute(UPSERT, params).rowcount == 1
