# Runbook: PMS events dead-lettered

**Alert:** `PmsEventsDeadLettered` (ticket)
Events failed 5 times, or were rejected outright (PMS answered 4xx, malformed payload),
and were moved to `pms-events-dlq`.

## Steps
1. Find out why: Loki `{app="pms-sync-worker"} |= "dead-lettered"`. The `reason` shows
   `pms unavailable` (transient) or `pms rejected` / `missing fields` (needs a code or data fix).
2. Transient and the PMS is healthy again: replay.
   ```bash
   kubectl -n hotel exec deploy/pms-sync-worker -- python3 -m app.replay --max 500
   ```
   Replays are safe: the booking upsert ignores versions it already has.
3. Rejected: don't replay blindly. Inspect a message (pull from `pms-events-dlq-sub`
   without acking), fix the cause, then replay.
