"""guest-api: guest messages, bookings, and the PMS webhook intake for a multi-tenant hotel SaaS."""

import asyncio
import json
import logging
import time
from datetime import date, datetime
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Path, Query, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field, ValidationError, model_validator
from starlette.concurrency import run_in_threadpool

from app import logs, metrics
from app.config import Settings
from app.publisher import MemoryPublisher, Publisher, PubSubPublisher
from app.ratelimit import TokenBucketLimiter
from app.security import api_key_valid, webhook_valid
from app.store import MemoryStore, PostgresStore, Store

log = logging.getLogger("guest-api")

HOTEL_ID = r"^[a-z0-9-]{3,40}$"
REF = r"^[A-Za-z0-9_-]{1,64}$"


class MessageIn(BaseModel):
    guest_ref: str = Field(pattern=REF)
    body: str = Field(min_length=1, max_length=2000)


class BookingIn(BaseModel):
    reservation_id: str = Field(pattern=REF)
    guest_ref: str = Field(pattern=REF)
    check_in: date
    check_out: date
    status: Literal["confirmed", "cancelled", "checked_in", "checked_out"] = "confirmed"

    @model_validator(mode="after")
    def dates_in_order(self) -> "BookingIn":
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")
        return self


class PmsEvent(BaseModel):
    event_id: str = Field(pattern=REF)
    type: Literal["reservation.created", "reservation.updated", "reservation.cancelled"]
    reservation_id: str = Field(pattern=REF)
    version: int = Field(ge=1)
    occurred_at: datetime


def create_app(settings: Settings, store: Store, publisher: Publisher) -> FastAPI:
    app = FastAPI(title="guest-api", docs_url=None, redoc_url=None, openapi_url=None)
    limiter = TokenBucketLimiter(settings.rate_limit_rps, settings.rate_limit_burst)
    metrics.DB_POOL_MAX.set(settings.db_pool_max)

    @app.middleware("http")
    async def observe(request: Request, call_next):
        start = time.perf_counter()
        if settings.extra_latency_ms and request.url.path.startswith("/v1/"):
            await asyncio.sleep(settings.extra_latency_ms / 1000)
        try:
            response = await call_next(request)
        except Exception:
            log.exception("unhandled error")
            response = Response(status_code=500)
        route = request.scope.get("route")
        label = route.path if route is not None else "unmatched"
        if label not in ("/metrics", "/healthz", "/readyz"):
            metrics.REQUESTS.labels(label, request.method, str(response.status_code)).inc()
            metrics.LATENCY.labels(label).observe(time.perf_counter() - start)
        return response

    def tenant(
        hotel_id: str = Path(pattern=HOTEL_ID),
        x_api_key: str | None = Header(default=None),
    ) -> str:
        """Authenticate first, then rate-limit: unauthenticated traffic can't fill buckets."""
        if not api_key_valid(settings.api_key_hashes, hotel_id, x_api_key):
            raise HTTPException(status_code=401, detail="invalid credentials")
        if not limiter.allow(hotel_id):
            metrics.RATE_LIMITED.inc()
            log.warning("rate limited", extra={"fields": {"hotel_id": hotel_id}})
            raise HTTPException(
                status_code=429, detail="rate limited", headers={"Retry-After": "1"}
            )
        return hotel_id

    def db(call, *args):
        try:
            return call(*args)
        except HTTPException:
            raise
        except Exception as exc:  # pool timeout, connection refused, ...
            log.error("database error", extra={"fields": {"error": type(exc).__name__}})
            raise HTTPException(status_code=503, detail="temporarily unavailable") from exc

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    @app.get("/readyz")
    def readyz(response: Response):
        ok = store.ping()
        response.status_code = 200 if ok else 503
        return {"status": "ready" if ok else "not ready"}

    @app.get("/metrics")
    def prometheus():
        stats = store.pool_stats()
        metrics.DB_POOL_IN_USE.set(stats["pool_in_use"])
        metrics.DB_POOL_WAITING.set(stats["requests_waiting"])
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.post("/v1/hotels/{hotel_id}/messages", status_code=201)
    def post_message(msg: MessageIn, hotel_id: str = Depends(tenant)):
        return db(store.add_message, hotel_id, msg.guest_ref, msg.body)

    @app.get("/v1/hotels/{hotel_id}/messages")
    def get_messages(hotel_id: str = Depends(tenant), limit: int = Query(50, ge=1, le=200)):
        return db(store.list_messages, hotel_id, limit)

    @app.put("/v1/hotels/{hotel_id}/bookings", status_code=200)
    def put_booking(booking: BookingIn, hotel_id: str = Depends(tenant)):
        return db(store.upsert_booking, hotel_id, booking.model_dump())

    @app.get("/v1/hotels/{hotel_id}/bookings")
    def get_bookings(hotel_id: str = Depends(tenant), limit: int = Query(50, ge=1, le=200)):
        return db(store.list_bookings, hotel_id, limit)

    @app.post("/v1/pms/hotels/{hotel_id}/webhooks", status_code=202)
    async def pms_webhook(
        request: Request,
        hotel_id: str = Path(pattern=HOTEL_ID),
        x_pms_timestamp: str | None = Header(default=None),
        x_pms_signature: str | None = Header(default=None),
    ):
        body = await request.body()
        if len(body) > 16_384:
            raise HTTPException(status_code=413, detail="payload too large")
        if not webhook_valid(
            settings.webhook_secret,
            x_pms_timestamp,
            x_pms_signature,
            body,
            settings.webhook_max_skew_s,
        ):
            metrics.PMS_EVENTS.labels("bad_signature").inc()
            raise HTTPException(status_code=401, detail="invalid signature")
        if not limiter.allow(f"pms:{hotel_id}"):
            metrics.RATE_LIMITED.inc()
            raise HTTPException(
                status_code=429, detail="rate limited", headers={"Retry-After": "1"}
            )
        try:
            event = PmsEvent.model_validate_json(body)
        except ValidationError as exc:
            metrics.PMS_EVENTS.labels("invalid").inc()
            raise HTTPException(status_code=422, detail="invalid event") from exc

        is_new = await run_in_threadpool(
            db, store.record_event, event.event_id, hotel_id, event.type
        )
        if not is_new:
            metrics.PMS_EVENTS.labels("duplicate").inc()
            return {"status": "duplicate"}

        payload = json.dumps({"hotel_id": hotel_id, **event.model_dump(mode="json")}).encode()
        try:
            await run_in_threadpool(
                publisher.publish, payload, hotel_id=hotel_id, event_id=event.event_id
            )
        except Exception as exc:
            # Undo the idempotency record so the PMS's own retry is accepted, not dropped.
            await run_in_threadpool(store.forget_event, event.event_id)
            metrics.PMS_EVENTS.labels("publish_failed").inc()
            log.error("publish failed", extra={"fields": {"event_id": event.event_id}})
            raise HTTPException(status_code=503, detail="try again") from exc

        metrics.PMS_EVENTS.labels("accepted").inc()
        return {"status": "accepted"}

    return app


def build() -> FastAPI:
    """Entry point for uvicorn --factory."""
    logs.setup()
    settings = Settings.from_env()
    if settings.use_memory_backends:
        store: Store = MemoryStore()
        publisher: Publisher = MemoryPublisher()
    else:
        if not settings.database_url:
            raise RuntimeError("DATABASE_URL is required")
        store = PostgresStore(
            settings.database_url, settings.db_pool_max, settings.db_pool_timeout_s
        )
        publisher = PubSubPublisher(settings.pubsub_project, settings.pubsub_topic)
    return create_app(settings, store, publisher)
