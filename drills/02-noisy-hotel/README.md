# Drill 02: one hotel floods the API

**Run:** `make drill-02` (2 minutes, needs Docker for k6)

## Scenario
One hotel's integration enters a retry loop without backoff: 200 requests per second.
Two other hotels send normal traffic (5 per second each).

## Hypothesis
The noisy hotel receives 429s with `Retry-After`. The quiet hotels never see a 429 and
stay under the 300 ms latency SLO. k6 thresholds encode this, so the drill passes or fails
on its own.

## What made it work
- Per-hotel token bucket (`services/guest-api/app/ratelimit.py`), applied after
  authentication so unauthenticated traffic can't fill buckets.
- Unit test `test_noisy_hotel_does_not_starve_others` proves the isolation without a cluster.
- Trade-off documented in ADR 0004 (per-pod limits loosen as the HPA scales).

## Results
| Run | Date | Alpine 429 % | Berlin p95 | Lisbon p95 | Quiet-hotel 429s | Pass |
|---|---|---|---|---|---|---|
| 1 | not yet run on a live cluster | | | | | |
