#!/usr/bin/env bash
# Drill 03: a release adds 600 ms to every API call. Detect it from the SLO, roll back.
source "$(dirname "$0")/../lib.sh"
pf hotel guest-api 18080:8080
pf monitoring kube-prometheus-stack-prometheus 19090:9090

step "pause the root app so the drill's override isn't reverted by self-heal"
kubectl -n argocd patch application root --type json -p '[{"op":"remove","path":"/spec/syncPolicy/automated"}]'

step "ship the bad release (guestApi.extraLatencyMs=600)"
kubectl -n argocd patch application hotel-platform --type merge \
  -p '{"spec":{"source":{"helm":{"parameters":[{"name":"guestApi.extraLatencyMs","value":"600"}]}}}}'
kubectl -n hotel rollout status deploy/guest-api --timeout=180s

step "steady traffic for 5 minutes"
docker run --rm --network host -v "$ROOT/loadtest/k6:/scripts" \
  -e BASE_URL=http://localhost:18080 -e KEY_BERLIN -e DURATION=5m grafana/k6:1.1.0 run /scripts/steady.js || true
echo "slow ratio (5m) = $(prom 'guest_api:slow_requests:ratio_rate5m')  -> GuestApiLatencyBudgetBurnFast should be firing"

step "roll back: remove the override (same effect as git revert), resume auto-sync"
kubectl -n argocd patch application hotel-platform --type json -p '[{"op":"remove","path":"/spec/source/helm/parameters"}]'
kubectl -n hotel rollout status deploy/guest-api --timeout=180s
kubectl -n argocd patch application root --type merge -p '{"spec":{"syncPolicy":{"automated":{"prune":true,"selfHeal":true}}}}'
echo "now write the postmortem: docs/team/postmortem-template.md"
