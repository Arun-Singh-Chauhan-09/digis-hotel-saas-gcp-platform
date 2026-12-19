# Drill 03: a release adds 600 ms to every request

**Run:** `make drill-03` (about 8 minutes)

## Scenario
A release ships with a slow code path. Nothing errors; everything is just slow.

## Hypothesis
Error-rate alerts stay quiet. `GuestApiLatencyBudgetBurnFast` pages within about
5 minutes, because 100% of requests break the 300 ms threshold (budget: 1%). Rolling back
through GitOps restores latency without touching the cluster by hand.

## Steps the script takes
1. Pause the root app's auto-sync so self-heal doesn't revert the drill.
2. Set `guestApi.extraLatencyMs=600` on the hotel-platform Application (the "bad release").
3. Send steady traffic with k6 and read `guest_api:slow_requests:ratio_rate5m`.
4. Remove the override (the same effect as `git revert`) and resume auto-sync.
5. Write a postmortem with [the template](../../docs/team/postmortem-template.md).

## Results
| Run | Date | Time to page | Slow ratio at peak | Time to restore | Postmortem |
|---|---|---|---|---|---|
| 1 | not yet run on a live cluster | | | | |
