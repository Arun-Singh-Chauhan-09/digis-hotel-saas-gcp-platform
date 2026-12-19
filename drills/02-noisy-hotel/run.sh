#!/usr/bin/env bash
# Drill 02: one hotel's integration goes into a retry loop and floods the API.
source "$(dirname "$0")/../lib.sh"
pf hotel guest-api 18080:8080
step "k6: hotel-alpine at 200 req/s, hotel-berlin and hotel-lisbon at 5 req/s each, 2 minutes"
docker run --rm --network host -v "$ROOT/loadtest/k6:/scripts" \
  -e BASE_URL=http://localhost:18080 -e KEY_ALPINE -e KEY_BERLIN -e KEY_LISBON \
  grafana/k6:1.1.0 run /scripts/noisy-hotel.js
echo "pass = the quiet hotels' thresholds held (no 429s, p95 < 300 ms) while alpine was throttled"
