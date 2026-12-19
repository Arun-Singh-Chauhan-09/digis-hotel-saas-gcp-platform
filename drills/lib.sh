# Shared helpers for the drill scripts.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck disable=SC1091
source "$ROOT/.local/api-keys.env"
PIDS=()

pf() { # namespace service local:remote
  kubectl -n "$1" port-forward "svc/$2" "$3" >/dev/null 2>&1 &
  PIDS+=($!)
  sleep 2
}
cleanup() { for p in "${PIDS[@]:-}"; do kill "$p" 2>/dev/null || true; done; }
trap cleanup EXIT

prom() { # instant PromQL query -> first value (or "n/a")
  curl -s --get "http://localhost:19090/api/v1/query" --data-urlencode "query=$1" \
    | python3 -c 'import json,sys; r=json.load(sys.stdin)["data"]["result"]; print(r[0]["value"][1] if r else "n/a")'
}
step() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }
