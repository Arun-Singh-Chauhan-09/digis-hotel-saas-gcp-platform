# 0002: PMS events via Pub/Sub; the worker dead-letters, Pub/Sub's policy is the backstop

- Status: Accepted
- Date: 2026-12-19

## Context
Each hotel's PMS sends webhooks and has to be called back for full reservation details.
PMS vendors are slow and go down. A webhook handler that calls the PMS synchronously
makes our API as unreliable as the worst PMS, and a lost booking is a real guest at a
real front desk without a room.

## Options
1. Process webhooks synchronously in guest-api.
2. Queue in Postgres (outbox table polled by the worker).
3. Pub/Sub topic + subscription, worker pulls.

## Decision
Option 3. guest-api verifies the signature, records the event ID (idempotency), publishes,
and answers 202 only after Pub/Sub confirms. The worker retries with backoff and moves
an event to a dead-letter topic after 5 attempts; a replay tool moves it back once the
PMS recovers.

The worker counts attempts and publishes to the DLQ **itself** instead of relying only on
the subscription's dead-letter policy, because the Pub/Sub emulator ignores dead-letter and
retry policies. One code path behaves the same on kind and GCP, so drill 01 tests the real
logic. The subscription's own policy (10 attempts) stays as a safety net if the worker
crashes in a loop.

## Consequences
- Webhook latency no longer depends on the PMS.
- Delivery is at-least-once, so the booking upsert is idempotent and version-guarded
  (`WHERE bookings.version < EXCLUDED.version`).
- If publishing fails after the event ID was recorded, the record is deleted and the PMS
  gets a 503, so its own retry is accepted. A transactional outbox would close the last
  small gap (process crash between insert and publish); revisit if it is ever observed.
- Backlog growth is visible through `pms_sync_lag_seconds` and, on GCP, the
  subscription's oldest-unacked-message age.
