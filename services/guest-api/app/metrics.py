"""Prometheus metrics. No hotel_id label: 600+ hotels would explode cardinality.
Per-hotel detail goes to the structured logs in Loki instead."""

from prometheus_client import Counter, Gauge, Histogram

REQUESTS = Counter("http_requests_total", "HTTP requests", ["route", "method", "code"])
LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["route"],
    # 0.3 s is the latency SLO threshold, so it must be a bucket boundary.
    buckets=(0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.5, 5.0),
)
RATE_LIMITED = Counter("guest_api_rate_limited_total", "Requests rejected by the per-hotel limiter")
PMS_EVENTS = Counter("guest_api_pms_events_total", "PMS webhooks received", ["result"])
DB_POOL_MAX = Gauge("guest_api_db_pool_max", "Configured DB pool size")
DB_POOL_IN_USE = Gauge("guest_api_db_pool_in_use", "DB connections checked out")
DB_POOL_WAITING = Gauge("guest_api_db_pool_waiting", "Requests waiting for a DB connection")
