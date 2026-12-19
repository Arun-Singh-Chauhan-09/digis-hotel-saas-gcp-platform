# Drill 04: scaling out exhausts Postgres connections

**Run:** `make drill-04` (about 3 minutes)

## Scenario
Traffic spikes at check-out time. Someone raises guest-api to 8 replicas with a pool of
10 each. Postgres allows 40 connections.

## Hypothesis
8 x 10 + the worker's 3 = 83 connections wanted, 35 allowed (5 reserved). New pods fail
to connect (`too many clients already`), never become Ready, and the scale-out makes
things worse instead of better.

## The fix
1. **Prevent:** the chart computes the worst case (`templates/guards.yaml`) and refuses to
   render a config that can exceed the budget. CI asserts that the guard fires.
2. **Mitigate:** the pool has a hard size and a 3 s checkout timeout, so when it is
   exhausted requests fail fast with 503 instead of hanging (`app/store.py`).
3. **Detect:** `GuestApiDbPoolSaturated` fires when requests queue for a connection.

The script first shows the guard rejecting the config, then bypasses it
(`database.skipConnectionBudgetCheck=true`) to reproduce the incident.

## Results
| Run | Date | Guard fired | Pods not Ready | "too many clients" seen | Notes |
|---|---|---|---|---|---|
| 1 | not yet run on a live cluster | | | | |
