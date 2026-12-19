import httpx

from app.sync import PmsRejected, PmsUnavailable


class HttpPmsClient:
    """Short timeouts on purpose: a hung PMS must not hold a worker thread.
    Retries are left to Pub/Sub redelivery, which already backs off."""

    def __init__(self, base_url: str, timeout_s: float = 3.0) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout_s)

    def get_reservation(self, hotel_id: str, reservation_id: str) -> dict:
        try:
            r = self._http.get(f"/v1/hotels/{hotel_id}/reservations/{reservation_id}")
        except httpx.HTTPError as exc:
            raise PmsUnavailable(type(exc).__name__) from exc
        if r.status_code >= 500 or r.status_code == 429:
            raise PmsUnavailable(f"status {r.status_code}")
        if r.status_code >= 400:
            raise PmsRejected(f"status {r.status_code}")
        return r.json()
