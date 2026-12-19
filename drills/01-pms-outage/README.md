# Drill 01: a hotel's PMS goes down

**Run:** `make drill-01` (about 4 minutes)

## Scenario
A hotel's property management system starts returning 503 for every request while
reservations keep arriving as webhooks.

## Hypothesis
- guest-api keeps accepting webhooks (202), because it never calls the PMS synchronously.
- The worker retries with backoff (3 s, 6 s, 12 s, 24 s locally; 10-600 s on GCP), then
  moves events to the dead-letter topic. `PmsEventsDeadLettered` fires.
- When the PMS recovers, a replay applies every event exactly once. Nothing is lost.

## What made it work (the fixes)
- Async intake: `services/guest-api/app/main.py` publishes to Pub/Sub, answers 202 only after Pub/Sub confirms.
- Retry or dead-letter is decided in pure code (`services/pms-sync-worker/app/sync.py`),
  with unit tests for each path.
- The emulator redelivers a nack instantly, which would burn all 5 attempts in under a
  second. The worker therefore waits before nacking when running locally (`NACK_DELAY_BASE_S`).
- Version-guarded upsert, so replays and redeliveries are harmless.

## Results
| Run | Date | Baseline applied | Dead-lettered | Applied after replay | Lost | Notes |
|---|---|---|---|---|---|---|
| 1 | not yet run on a live cluster | | | | | |
