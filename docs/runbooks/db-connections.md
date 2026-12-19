# Runbook: database connections

**Alert:** `GuestApiDbPoolSaturated` (ticket). Pages usually arrive as error or latency burn.
Symptoms: 503 `temporarily unavailable`, pods not Ready, Postgres logs
`too many clients already`.

## Why it happens
Every pod holds up to `dbPoolMax` connections. Worst case is
`guest-api maxReplicas x dbPoolMax + worker replicas x dbPoolMax`, which must stay below
`max_connections - reserved`. The Helm chart refuses to render a config that breaks this
(drill 04), so this alert usually means slow queries hold connections, not too many pods.

## Steps
1. `guest_api_db_pool_in_use` vs `guest_api_db_pool_max`: are pools full?
2. Cloud SQL Query Insights: any slow query or lock wait (`log_lock_waits` is on)?
3. Short term: restart the pods holding connections only if they are stuck; don't scale
   out (that makes it worse).
4. Long term: fix the query, or add PgBouncer in transaction mode if many small pods are needed.
