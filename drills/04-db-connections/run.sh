#!/usr/bin/env bash
# Drill 04: scaling out guest-api exhausts Postgres connections.
source "$(dirname "$0")/../lib.sh"
CHART="$ROOT/deploy/helm/hotel-platform"

step "the guard: 8 replicas x pool 10 + worker 3 = 83 > 35 allowed. The chart refuses to render:"
helm template t "$CHART" -f "$CHART/values-local.yaml" \
  --set guestApi.hpa.enabled=false --set guestApi.replicas=8 --set guestApi.dbPoolMax=10 2>&1 | tail -1 || true

step "reproduce the incident with the guard bypassed (what happened before it existed)"
kubectl -n argocd patch application root --type json -p '[{"op":"remove","path":"/spec/syncPolicy/automated"}]'
kubectl -n argocd patch application hotel-platform --type merge -p '{"spec":{"source":{"helm":{"parameters":[
  {"name":"guestApi.hpa.enabled","value":"false"},{"name":"guestApi.replicas","value":"8"},
  {"name":"guestApi.dbPoolMax","value":"10"},{"name":"database.skipConnectionBudgetCheck","value":"true"}]}}}}'
sleep 90
kubectl -n hotel get pods -l app.kubernetes.io/name=guest-api
echo "expected: some pods never become Ready; logs show 'too many clients already'"
kubectl -n hotel logs -l app.kubernetes.io/name=guest-api --tail=3 --prefix | grep -i "too many" || true

step "restore"
kubectl -n argocd patch application hotel-platform --type json -p '[{"op":"remove","path":"/spec/source/helm/parameters"}]'
kubectl -n argocd patch application root --type merge -p '{"spec":{"syncPolicy":{"automated":{"prune":true,"selfHeal":true}}}}'
