SHELL := /usr/bin/env bash
SERVICES := guest-api pms-sync-worker pms-simulator
CLUSTER := hotel

.PHONY: help up kind-up images deploy status pf test lint rules-test helm-check down \
        drill-01 drill-02 drill-03 drill-04

help: ## list targets
	@grep -E '^[a-z0-9-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

up: kind-up images deploy ## create cluster, build images, deploy everything via Argo CD

kind-up: ## create the kind cluster and bootstrap secrets + Argo CD
	kind create cluster --config kind/cluster.yaml
	./kind/bootstrap.sh

images: ## build the three service images and load them into kind
	@for s in $(SERVICES); do \
	  docker build -t hotel/$$s:local services/$$s && kind load docker-image hotel/$$s:local --name $(CLUSTER); \
	done

deploy: ## hand the cluster to Argo CD (app of apps)
	kubectl apply -f deploy/argocd/root-local.yaml

status: ## Argo CD app health + hotel pods
	kubectl -n argocd get applications
	kubectl -n hotel get pods -o wide

pf: ## port-forward guest-api :8080, simulator :8081, Grafana :3000, Prometheus :9090
	@trap 'kill 0' EXIT; \
	kubectl -n hotel port-forward svc/guest-api 8080:8080 & \
	kubectl -n hotel port-forward svc/pms-simulator 8081:8080 & \
	kubectl -n monitoring port-forward svc/kube-prometheus-stack-grafana 3000:80 & \
	kubectl -n monitoring port-forward svc/kube-prometheus-stack-prometheus 9090:9090 & \
	wait

test: ## unit tests for all services
	@for s in $(SERVICES); do (cd services/$$s && python3 -m pytest -q) || exit 1; done

lint: ## ruff + terraform fmt
	ruff check services && ruff format --check services
	terraform fmt -check -recursive terraform

rules-test: ## promtool unit tests for the SLO alerts
	docker run --rm -v "$$PWD:/w" -w /w --entrypoint promtool prom/prometheus:v3.5.0 \
	  test rules deploy/observability/tests/slo_test.yaml

helm-check: ## lint + render the chart for every environment
	@for v in local dev prod; do \
	  helm lint deploy/helm/hotel-platform -f deploy/helm/hotel-platform/values-$$v.yaml || exit 1; \
	done

drill-01: ## PMS outage: retries, dead-letter, replay
	./drills/01-pms-outage/run.sh
drill-02: ## noisy hotel: per-tenant rate limiting under load
	./drills/02-noisy-hotel/run.sh
drill-03: ## bad deploy: latency SLO burn, then rollback
	./drills/03-bad-deploy/run.sh
drill-04: ## DB connection exhaustion and the render-time guard
	./drills/04-db-connections/run.sh

down: ## delete the kind cluster
	kind delete cluster --name $(CLUSTER)
