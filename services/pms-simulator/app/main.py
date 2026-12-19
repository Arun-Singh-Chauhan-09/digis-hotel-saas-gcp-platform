"""A fake hotel PMS for local runs and drills. Never deployed to GCP.

- GET  /v1/hotels/{hotel}/reservations/{id}  what the worker calls
- POST /admin/chaos   {"error_rate": 0..1, "latency_ms": n}  drill 01 switch
- POST /admin/emit    {"hotel_id": "...", "count": n}  sends signed webhooks to guest-api
"""

import json
import os
import random
import threading
import time
import uuid
from datetime import UTC, date, datetime, timedelta

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

GUEST_API_URL = os.environ.get("GUEST_API_URL", "http://guest-api:8080")
SECRET = os.environ.get("PMS_WEBHOOK_SECRET", "")


class Chaos(BaseModel):
    error_rate: float = Field(0.0, ge=0, le=1)
    latency_ms: int = Field(0, ge=0, le=30_000)


class Emit(BaseModel):
    hotel_id: str = Field(pattern=r"^[a-z0-9-]{3,40}$")
    count: int = Field(10, ge=1, le=5000)


def sign(secret: str, ts: str, body: bytes) -> str:
    import hashlib
    import hmac

    return (
        "sha256=" + hmac.new(secret.encode(), ts.encode() + b"." + body, hashlib.sha256).hexdigest()
    )


def build() -> FastAPI:
    app = FastAPI(title="pms-simulator", docs_url=None, redoc_url=None, openapi_url=None)
    state = {"chaos": Chaos()}
    reservations: dict[tuple[str, str], dict] = {}
    lock = threading.Lock()

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    @app.post("/admin/chaos")
    def set_chaos(c: Chaos):
        state["chaos"] = c
        return c

    @app.get("/v1/hotels/{hotel_id}/reservations/{reservation_id}")
    def get_reservation(hotel_id: str, reservation_id: str):
        c: Chaos = state["chaos"]
        if c.latency_ms:
            time.sleep(c.latency_ms / 1000)
        if random.random() < c.error_rate:  # noqa: S311 - simulation, not crypto
            raise HTTPException(status_code=503, detail="PMS unavailable")
        with lock:
            res = reservations.get((hotel_id, reservation_id))
        if res is None:
            raise HTTPException(status_code=404, detail="unknown reservation")
        return res

    @app.post("/admin/emit")
    def emit(e: Emit):
        sent = failed = 0
        with httpx.Client(base_url=GUEST_API_URL, timeout=5) as http:
            for _ in range(e.count):
                rid = f"res-{uuid.uuid4().hex[:10]}"
                check_in = date.today() + timedelta(days=random.randint(1, 60))  # noqa: S311
                with lock:
                    reservations[(e.hotel_id, rid)] = {
                        "reservation_id": rid,
                        "guest_ref": f"guest-{uuid.uuid4().hex[:8]}",
                        "status": "confirmed",
                        "check_in": check_in.isoformat(),
                        "check_out": (check_in + timedelta(days=2)).isoformat(),
                    }
                body = json.dumps(
                    {
                        "event_id": f"evt-{uuid.uuid4().hex}",
                        "type": "reservation.created",
                        "reservation_id": rid,
                        "version": 1,
                        "occurred_at": datetime.now(UTC).isoformat(),
                    }
                ).encode()
                ts = str(int(time.time()))
                r = http.post(
                    f"/v1/pms/hotels/{e.hotel_id}/webhooks",
                    content=body,
                    headers={
                        "X-PMS-Timestamp": ts,
                        "X-PMS-Signature": sign(SECRET, ts, body),
                        "Content-Type": "application/json",
                    },
                )
                sent += r.status_code == 202
                failed += r.status_code != 202
        return {"sent": sent, "failed": failed}

    return app
