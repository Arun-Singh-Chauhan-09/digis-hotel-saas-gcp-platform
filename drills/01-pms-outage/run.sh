#!/usr/bin/env bash
# Drill 01: a hotel's PMS goes down. Nothing may be lost.
source "$(dirname "$0")/../lib.sh"
pf hotel pms-simulator 18081:8080
pf monitoring kube-prometheus-stack-prometheus 19090:9090
emit() { curl -s -X POST localhost:18081/admin/emit -H 'Content-Type: application/json' \
  -d "{\"hotel_id\":\"hotel-alpine\",\"count\":$1}"; echo; }
chaos() { curl -s -X POST localhost:18081/admin/chaos -H 'Content-Type: application/json' -d "$1" >/dev/null; }
applied='sum(pms_sync_events_total{result="applied"})'
dead='sum(pms_sync_events_total{result="dead_letter"})'

step "baseline: 20 events with a healthy PMS"
chaos '{"error_rate":0}'
emit 20; sleep 30
echo "applied=$(prom "$applied")"

step "break: PMS returns 503 for every call, send 30 more events"
chaos '{"error_rate":1}'
emit 30
echo "watching retries for 90 s (worker backs off 3/6/12/24 s, then dead-letters)"
sleep 90
echo "retries/s=$(prom 'sum(rate(pms_sync_events_total{result="retry"}[1m]))')  dead_lettered=$(prom "$dead")"
echo "expected: PmsEventsDeadLettered firing in Alertmanager; guest-api still answering 202"

step "fix: PMS recovers, replay the dead-letter queue"
chaos '{"error_rate":0}'
kubectl -n hotel exec deploy/pms-sync-worker -- python3 -m app.replay --max 500
sleep 30
echo "applied=$(prom "$applied")  (should be baseline + 30: nothing lost)"
