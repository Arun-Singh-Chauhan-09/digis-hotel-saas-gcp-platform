# Runbook: PMS sync lag / retries / worker down

**Alerts:** `PmsSyncLagHigh` (page), `PmsSyncRetriesHigh` (ticket), `PmsSyncWorkerDown` (page)
**Impact:** new and changed bookings from hotels show up late in the guest app. Events
are safe in Pub/Sub (7-day retention); this is delay, not loss.

## First 5 minutes
1. Worker running? `kubectl -n hotel get pods -l app.kubernetes.io/name=pms-sync-worker`
2. Which result dominates? Grafana panel "PMS events by result".
   Mostly `retry` means a PMS is failing. Mostly nothing means the worker isn't consuming.
3. Which hotel? Loki: `{app="pms-sync-worker"} |= "retrying"`, then read `hotel_id`.
4. On GCP: subscription `pms-events-sync`, metric "Oldest unacked message age".

## Fix
- One PMS down: nothing to do on our side but inform the hotel; the worker backs off and
  dead-letters after 5 attempts. Replay once it recovers ([pms-dead-letters.md](pms-dead-letters.md)).
- Worker crashlooping: check logs, roll back if it started at a deploy.
- Throughput too low: raise `worker.replicas` (re-check the DB connection budget).
