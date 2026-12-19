#!/usr/bin/env bash
# Creates namespaces, local-only secrets and Argo CD on a fresh kind cluster.
# Secrets are random per run and stored under .local/ (gitignored), never in git.
set -euo pipefail
cd "$(dirname "$0")/.."

ARGOCD_VERSION="${ARGOCD_VERSION:-stable}"   # pin a release tag (e.g. v3.x.y) for repeatable runs
mkdir -p .local && chmod 700 .local

echo "==> namespaces"
kubectl create namespace hotel --dry-run=client -o yaml | kubectl apply -f -
kubectl label namespace hotel pod-security.kubernetes.io/enforce=restricted --overwrite
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -

echo "==> secrets (random, local only)"
rand() { openssl rand -hex "${1:-24}"; }
: > .local/api-keys.env
HASHES="{"
for hotel in hotel-alpine hotel-berlin hotel-lisbon; do
  key="$(rand 24)"
  var="KEY_$(echo "${hotel#hotel-}" | tr '[:lower:]' '[:upper:]')"
  echo "${var}=${key}" >> .local/api-keys.env
  HASHES+="\"${hotel}\":\"$(printf '%s' "$key" | sha256sum | cut -d' ' -f1)\","
done
HASHES="${HASHES%,}}"
chmod 600 .local/api-keys.env

kubectl -n hotel create secret generic hotel-platform-secrets \
  --from-literal=HOTEL_API_KEY_HASHES_JSON="$HASHES" \
  --from-literal=PMS_WEBHOOK_SECRET="$(rand 32)" \
  --from-literal=POSTGRES_PASSWORD="$(rand 16)" \
  --dry-run=client -o yaml | kubectl apply -f -

GRAFANA_PW="$(rand 12)"
kubectl -n monitoring create secret generic grafana-admin \
  --from-literal=admin-user=admin --from-literal=admin-password="$GRAFANA_PW" \
  --dry-run=client -o yaml | kubectl apply -f -
echo "GRAFANA_PASSWORD=${GRAFANA_PW}" > .local/grafana.env && chmod 600 .local/grafana.env

echo "==> argo cd (${ARGOCD_VERSION})"
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -n argocd --server-side --force-conflicts \
  -f "https://raw.githubusercontent.com/argoproj/argo-cd/${ARGOCD_VERSION}/manifests/install.yaml"
kubectl -n argocd rollout status deploy/argocd-repo-server --timeout=300s

echo "==> done. API keys: .local/api-keys.env   Grafana: .local/grafana.env"
