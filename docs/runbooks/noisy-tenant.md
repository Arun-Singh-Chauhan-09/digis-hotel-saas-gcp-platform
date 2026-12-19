# Runbook: a hotel is being rate limited continuously

**Alert:** `GuestApiTenantThrottled` (ticket)
The limiter is doing its job: other hotels are protected. Someone still has to find out why.

## Steps
1. Which hotel? Loki: `{app="guest-api"} |= "rate limited" | json | line_format "{{.hotel_id}}"`
2. Contact the hotel / integration partner: usually a retry loop without backoff.
3. If the traffic is legitimate (big chain, new feature), raise the limit for everyone or
   plan per-hotel limits (ADR 0004 notes when to move limits to Memorystore).
