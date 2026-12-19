# 0001: Zonal GKE Standard with a Spot pool, not Autopilot

- Status: Accepted
- Date: 2026-12-19

## Context
The platform runs a handful of always-on services (guest-api, pms-sync-worker) plus an
observability stack. Hotels expect the guest app to work at check-in time, but a few
minutes of degraded service during a zonal outage is tolerable for dev, and prod can be
revisited when we have real traffic numbers.

## Options
1. **Autopilot.** No node management, pay per pod request. Simple, but pod-level pricing
   is higher for steady workloads, DaemonSets (Alloy) are billed per node-equivalent, and
   some privileged add-ons are restricted.
2. **Regional Standard.** Control plane and nodes in three zones. Highest availability,
   but the control-plane fee is not covered by the free tier and node count triples.
3. **Zonal Standard** with a small on-demand system pool and an autoscaling Spot pool.

## Decision
Option 3. The free tier covers the control-plane fee of one zonal cluster, Spot nodes cut
app-node cost by roughly 60-90%, and the app pool can scale to zero at night in dev.
Everything the apps need to survive Spot eviction is already there: PDBs, readiness
probes, graceful SIGTERM handling in the worker, and Pub/Sub redelivery.

## Consequences
- A zone outage takes the cluster down. Pub/Sub keeps PMS events, so nothing is lost,
  only delayed. Prod moves to a regional cluster once SLAs to hotels require it.
- Upgrades briefly interrupt the zonal control plane (workloads keep running).
- We own node pool sizing; cluster autoscaler and `cost_management_config` make it visible.
