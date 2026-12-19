# Composition of the whole platform for one environment. envs/dev and envs/prod call
# this with different sizes, so the two environments cannot drift in shape.

locals {
  labels = merge(var.labels, { env = var.env, app = "hotel-platform", managed-by = "terraform" })
  name   = "hotel-${var.env}"
}

resource "google_project_service" "apis" {
  for_each = toset([
    "compute.googleapis.com",
    "container.googleapis.com",
    "sqladmin.googleapis.com",
    "servicenetworking.googleapis.com",
    "pubsub.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "iamcredentials.googleapis.com",
    "sts.googleapis.com",
    "binaryauthorization.googleapis.com",
    "billingbudgets.googleapis.com",
  ])
  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

module "network" {
  source     = "../network"
  project_id = var.project_id
  region     = var.region
  name       = local.name

  depends_on = [google_project_service.apis]
}

module "gke" {
  source              = "../gke"
  project_id          = var.project_id
  name                = local.name
  zone                = var.zone
  network_id          = module.network.network_id
  subnet_id           = module.network.subnet_id
  authorized_networks = var.authorized_networks
  rbac_security_group = var.rbac_security_group
  apps_spot           = var.apps_spot
  apps_min_nodes      = var.apps_min_nodes
  apps_max_nodes      = var.apps_max_nodes
  deletion_protection = var.deletion_protection
  labels              = local.labels
}

module "registry" {
  source     = "../registry"
  project_id = var.project_id
  region     = var.region
  labels     = local.labels

  depends_on = [google_project_service.apis]
}

module "pubsub" {
  source     = "../pubsub"
  project_id = var.project_id
  labels     = local.labels

  depends_on = [google_project_service.apis]
}

module "iam" {
  source                 = "../iam"
  project_id             = var.project_id
  region                 = var.region
  name                   = local.name
  github_repository      = var.github_repository
  github_repository_id   = var.github_repository_id
  github_owner_id        = var.github_owner_id
  registry_repository_id = module.registry.repository_id
  workloads = {
    api = {
      k8s_service_account = "guest-api"
      cloudsql            = true
      publish_topics      = [module.pubsub.topic]
      subscriptions       = []
    }
    worker = {
      k8s_service_account = "pms-sync-worker"
      cloudsql            = true
      publish_topics      = [module.pubsub.dlq_topic]
      subscriptions       = [module.pubsub.subscription, module.pubsub.dlq_subscription]
    }
    eso = {
      k8s_service_account = "external-secrets"
      k8s_namespace       = "external-secrets"
      cloudsql            = false
      publish_topics      = []
      subscriptions       = []
    }
  }
}

module "cloudsql" {
  source                      = "../cloudsql"
  project_id                  = var.project_id
  region                      = var.region
  name                        = "${local.name}-pg"
  network_self_link           = module.network.network_self_link
  private_services_connection = module.network.private_services_connection
  tier                        = var.db_tier
  high_availability           = var.db_high_availability
  point_in_time_recovery      = var.db_point_in_time_recovery
  max_connections             = var.db_max_connections
  iam_service_accounts        = [module.iam.workload_emails["api"], module.iam.workload_emails["worker"]]
  deletion_protection         = var.deletion_protection
  labels                      = local.labels
}

module "secrets" {
  source     = "../secrets"
  project_id = var.project_id
  region     = var.region
  labels     = local.labels
  secrets = {
    "hotel-api-key-hashes" = [module.iam.workload_emails["eso"]]
    "pms-webhook-secret"   = [module.iam.workload_emails["eso"]]
  }

  depends_on = [google_project_service.apis]
}

module "budget" {
  source          = "../budget"
  billing_account = var.billing_account
  project_id      = var.project_id
  name            = local.name
  monthly_eur     = var.monthly_budget_eur

  depends_on = [google_project_service.apis]
}
