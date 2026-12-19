# 0004: Per-pod in-memory rate limiting per hotel, Redis only when needed

- Status: Accepted
- Date: 2026-12-19

## Context
600+ hotels share the API. One broken integration in a retry loop can take capacity from
everyone else (drill 02).

## Options
1. Global limit only. Protects the service but punishes every hotel for one.
2. Per-hotel token bucket in each pod's memory.
3. Per-hotel token bucket in Redis/Memorystore, exact across pods.

## Decision
Option 2 now. Authentication runs first, so only real hotels get buckets, and memory stays
bounded by the number of hotels. With N replicas a hotel's effective limit is about N x
the configured rate. That is acceptable because the goal is isolation, not billing-grade
accuracy.

## Consequences
- No extra infrastructure, no extra network hop on every request.
- Limits loosen as the HPA scales out. Move to Memorystore when limits become part of a
  contract with hotels, or when replicas exceed about 10.
- 429 responses carry `Retry-After`, and `guest_api_rate_limited_total` plus the Loki logs
  show which hotel is being throttled.
