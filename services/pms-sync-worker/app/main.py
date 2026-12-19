"""pms-sync-worker: pulls PMS events from Pub/Sub and syncs reservations into Postgres."""

import json
import logging
import os
import signal
import threading
import time
from datetime import UTC, datetime

from prometheus_client import Counter, Histogram, start_http_server

from app.attempts import AttemptTracker
from app.pms_client import HttpPmsClient
from app.store import PostgresBookingStore
from app.sync import Action, Outcome, Result, decide, process_event

log = logging.getLogger("pms-sync-worker")

EVENTS = Counter("pms_sync_events_total", "Events handled", ["result"])
LAG = Histogram(
    "pms_sync_lag_seconds",
    "Time from the PMS event to it being applied",
    buckets=(1, 5, 15, 30, 60, 120, 300, 600, 1800, 3600),
)
PROCESSING = Histogram("pms_sync_processing_seconds", "Time to handle one event")


def ensure_emulator_topology(project: str, topic: str, sub: str, dlq: str, dlq_sub: str) -> None:
    """Only on kind: create topics/subscriptions in the emulator. On GCP, Terraform owns them."""
    from google.api_core.exceptions import AlreadyExists
    from google.cloud import pubsub_v1

    pub, subscriber = pubsub_v1.PublisherClient(), pubsub_v1.SubscriberClient()
    for t in (topic, dlq):
        try:
            pub.create_topic(name=pub.topic_path(project, t))
        except AlreadyExists:
            pass
    for s, t in ((sub, topic), (dlq_sub, dlq)):
        try:
            subscriber.create_subscription(
                name=subscriber.subscription_path(project, s),
                topic=pub.topic_path(project, t),
                ack_deadline_seconds=60,
            )
        except AlreadyExists:
            pass


def main() -> None:
    logging.basicConfig(level="INFO", format='{"level":"%(levelname)s","msg":"%(message)s"}')
    from google.cloud import pubsub_v1

    project = os.environ.get("PUBSUB_PROJECT", "local-project")
    topic = os.environ.get("PUBSUB_TOPIC", "pms-events")
    sub_name = os.environ.get("PUBSUB_SUBSCRIPTION", "pms-events-sync")
    dlq_topic = os.environ.get("PUBSUB_DLQ_TOPIC", "pms-events-dlq")
    max_attempts = int(os.environ.get("MAX_ATTEMPTS", "5"))
    # On GCP the subscription's retry_policy backs off redeliveries (10s..600s). The
    # emulator ignores retry policies and redelivers a nack instantly, so locally the
    # worker waits before nacking: 3, 6, 12, 24 s with the default base of 3.
    nack_delay_base = float(os.environ.get("NACK_DELAY_BASE_S", "0"))

    if os.environ.get("PUBSUB_EMULATOR_HOST"):
        ensure_emulator_topology(project, topic, sub_name, dlq_topic, f"{dlq_topic}-sub")

    start_http_server(int(os.environ.get("METRICS_PORT", "9000")))
    pms = HttpPmsClient(os.environ["PMS_BASE_URL"])
    store = PostgresBookingStore(
        os.environ["DATABASE_URL"], int(os.environ.get("DB_POOL_MAX", "4"))
    )
    publisher = pubsub_v1.PublisherClient()
    dlq_path = publisher.topic_path(project, dlq_topic)
    attempts = AttemptTracker()

    def callback(message) -> None:
        with PROCESSING.time():
            try:
                event = json.loads(message.data)
            except ValueError:
                event = {}
            result = (
                process_event(event, pms, store) if event else Result(Outcome.POISON, "not json")
            )
            attempt = attempts.attempt(message.message_id, message.delivery_attempt)
            action = decide(result, attempt, max_attempts)
            fields = (
                f"event_id={event.get('event_id')} hotel_id={event.get('hotel_id')} "
                f"attempt={attempt}"
            )

            if action is Action.ACK:
                if result.outcome is Outcome.APPLIED and event.get("occurred_at"):
                    occurred = datetime.fromisoformat(event["occurred_at"].replace("Z", "+00:00"))
                    LAG.observe((datetime.now(UTC) - occurred).total_seconds())
                EVENTS.labels(result.outcome.value).inc()
                attempts.forget(message.message_id)
                message.ack()
            elif action is Action.NACK:
                EVENTS.labels("retry").inc()
                log.warning("retrying %s reason=%s", fields, result.reason)
                if nack_delay_base:
                    time.sleep(min(30.0, nack_delay_base * 2 ** (attempt - 1)))
                message.nack()
            else:
                publisher.publish(
                    dlq_path,
                    message.data,
                    reason=result.reason[:200],
                    original_message_id=message.message_id,
                ).result(timeout=10)
                EVENTS.labels("dead_letter").inc()
                log.error("dead-lettered %s reason=%s", fields, result.reason)
                attempts.forget(message.message_id)
                message.ack()

    subscriber = pubsub_v1.SubscriberClient()
    sub_path = subscriber.subscription_path(project, sub_name)
    flow = pubsub_v1.types.FlowControl(max_messages=int(os.environ.get("MAX_IN_FLIGHT", "10")))
    future = subscriber.subscribe(sub_path, callback=callback, flow_control=flow)
    log.info("listening on %s", sub_path)

    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    stop.wait()
    log.info("shutting down: finishing in-flight messages")
    future.cancel()
    future.result(timeout=30)


if __name__ == "__main__":
    main()
