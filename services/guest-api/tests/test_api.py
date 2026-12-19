import json
import time

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.publisher import MemoryPublisher  # noqa: E402
from app.security import hash_key, sign_webhook  # noqa: E402
from app.store import MemoryStore  # noqa: E402

SECRET = "webhook-secret"


@pytest.fixture
def ctx():
    settings = Settings(
        api_key_hashes={"hotel-a": hash_key("key-a"), "hotel-b": hash_key("key-b")},
        webhook_secret=SECRET,
        rate_limit_rps=1,
        rate_limit_burst=5,
    )
    store, pub = MemoryStore(), MemoryPublisher()
    return TestClient(create_app(settings, store, pub)), store, pub


def signed(body: dict):
    raw = json.dumps(body).encode()
    ts = str(int(time.time()))
    return raw, {"X-PMS-Timestamp": ts, "X-PMS-Signature": sign_webhook(SECRET, ts, raw)}


EVENT = {
    "event_id": "evt-1",
    "type": "reservation.created",
    "reservation_id": "res-1",
    "version": 1,
    "occurred_at": "2026-12-19T10:00:00Z",
}


def test_tenant_isolation(ctx):
    client, _, _ = ctx
    r = client.post(
        "/v1/hotels/hotel-a/messages",
        json={"guest_ref": "g1", "body": "hi"},
        headers={"X-API-Key": "key-a"},
    )
    assert r.status_code == 201
    # hotel-b's key cannot read hotel-a's messages
    r = client.get("/v1/hotels/hotel-a/messages", headers={"X-API-Key": "key-b"})
    assert r.status_code == 401
    r = client.get("/v1/hotels/hotel-b/messages", headers={"X-API-Key": "key-b"})
    assert r.json() == []


def test_rate_limit_returns_429(ctx):
    client, _, _ = ctx
    codes = [
        client.get("/v1/hotels/hotel-a/bookings", headers={"X-API-Key": "key-a"}).status_code
        for _ in range(8)
    ]
    assert codes.count(429) >= 2
    assert (
        client.get("/v1/hotels/hotel-b/bookings", headers={"X-API-Key": "key-b"}).status_code == 200
    )


def test_booking_dates_validated(ctx):
    client, _, _ = ctx
    bad = {
        "reservation_id": "r1",
        "guest_ref": "g1",
        "check_in": "2026-12-20",
        "check_out": "2026-12-19",
    }
    assert (
        client.put(
            "/v1/hotels/hotel-a/bookings", json=bad, headers={"X-API-Key": "key-a"}
        ).status_code
        == 422
    )


def test_webhook_accepted_once_then_duplicate(ctx):
    client, _, pub = ctx
    raw, headers = signed(EVENT)
    assert client.post("/v1/pms/hotels/hotel-a/webhooks", content=raw, headers=headers).json() == {
        "status": "accepted"
    }
    assert client.post("/v1/pms/hotels/hotel-a/webhooks", content=raw, headers=headers).json() == {
        "status": "duplicate"
    }
    assert len(pub.published) == 1


def test_webhook_bad_signature(ctx):
    client, _, _ = ctx
    raw, headers = signed(EVENT)
    headers["X-PMS-Signature"] = "sha256=deadbeef"
    assert (
        client.post("/v1/pms/hotels/hotel-a/webhooks", content=raw, headers=headers).status_code
        == 401
    )


def test_publish_failure_lets_pms_retry(ctx):
    client, store, pub = ctx
    raw, headers = signed(EVENT)
    pub.fail = True
    assert (
        client.post("/v1/pms/hotels/hotel-a/webhooks", content=raw, headers=headers).status_code
        == 503
    )
    pub.fail = False
    assert client.post("/v1/pms/hotels/hotel-a/webhooks", content=raw, headers=headers).json() == {
        "status": "accepted"
    }


def test_metrics_exposed(ctx):
    client, _, _ = ctx
    body = client.get("/metrics").text
    assert "http_request_duration_seconds" in body
    assert "guest_api_db_pool_max" in body
