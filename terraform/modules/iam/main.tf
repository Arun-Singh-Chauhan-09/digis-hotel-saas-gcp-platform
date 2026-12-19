# Identities with no keys:
#  - each workload's Kubernetes SA impersonates its own Google SA (Workload Identity)
#  - GitHub Actions gets short-lived tokens through Workload Identity Federation,
#    restricted to one repository and its main branch

resource "google_service_account" "workload" {
  for_each     = var.workloads
  project      = var.project_id
  account_id   = "${var.name}-${each.key}"
  display_name = "Workload ${each.key} (${var.name})"
}

resource "google_service_account_iam_member" "workload_identity" {
  for_each           = var.workloads
  service_account_id = google_service_account.workload[each.key].name
  role               = "roles/iam.workloadIdentityUser"
  member             = "serviceAccount:${var.project_id}.svc.id.goog[${coalesce(each.value.k8s_namespace, var.k8s_namespace)}/${each.value.k8s_service_account}]"
}

# Cloud SQL: connect through the proxy and log in as an IAM user.
resource "google_project_iam_member" "sql_client" {
  for_each = { for k, v in var.workloads : k => v if v.cloudsql }
  project  = var.project_id
  role     = "roles/cloudsql.client"
  member   = "serviceAccount:${google_service_account.workload[each.key].email}"
}

resource "google_project_iam_member" "sql_instance_user" {
  for_each = { for k, v in var.workloads : k => v if v.cloudsql }
  project  = var.project_id
  role     = "roles/cloudsql.instanceUser"
  member   = "serviceAccount:${google_service_account.workload[each.key].email}"
}

# Pub/Sub: grants on the individual topic/subscription, never project-wide.
resource "google_pubsub_topic_iam_member" "publish" {
  for_each = { for pair in flatten([
    for k, v in var.workloads : [for t in v.publish_topics : { key = "${k}-${t}", wl = k, topic = t }]
  ]) : pair.key => pair }
  project = var.project_id
  topic   = each.value.topic
  role    = "roles/pubsub.publisher"
  member  = "serviceAccount:${google_service_account.workload[each.value.wl].email}"
}

resource "google_pubsub_subscription_iam_member" "subscribe" {
  for_each = { for pair in flatten([
    for k, v in var.workloads : [for s in v.subscriptions : { key = "${k}-${s}", wl = k, sub = s }]
  ]) : pair.key => pair }
  project      = var.project_id
  subscription = each.value.sub
  role         = "roles/pubsub.subscriber"
  member       = "serviceAccount:${google_service_account.workload[each.value.wl].email}"
}

# ---- GitHub Actions -> GCP, no JSON keys ----
resource "google_iam_workload_identity_pool" "github" {
  project                   = var.project_id
  workload_identity_pool_id = "${var.name}-github"
  display_name              = "GitHub Actions"
}

resource "google_iam_workload_identity_pool_provider" "github" {
  project                            = var.project_id
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github"
  display_name                       = "GitHub OIDC"

  attribute_mapping = {
    "google.subject"                = "assertion.sub"
    "attribute.repository_id"       = "assertion.repository_id"
    "attribute.repository_owner_id" = "assertion.repository_owner_id"
  }
  # Repository and owner *names* can be re-registered by someone else after a rename or
  # deletion, so the trust is pinned to GitHub's immutable numeric IDs plus the exact
  # subject (this repo, main branch). Tokens from anywhere else are rejected by GCP.
  attribute_condition = join(" && ", [
    "assertion.sub == 'repo:${var.github_repository}:ref:refs/heads/main'",
    "assertion.repository_id == '${var.github_repository_id}'",
    "assertion.repository_owner_id == '${var.github_owner_id}'",
  ])

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account" "ci" {
  project      = var.project_id
  account_id   = "${var.name}-ci"
  display_name = "CI image publisher (${var.name})"
}

resource "google_service_account_iam_member" "ci_federation" {
  service_account_id = google_service_account.ci.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository_id/${var.github_repository_id}"
}

# CI may push images to this one repository and nothing else.
resource "google_artifact_registry_repository_iam_member" "ci_writer" {
  project    = var.project_id
  location   = var.region
  repository = var.registry_repository_id
  role       = "roles/artifactregistry.writer"
  member     = "serviceAccount:${google_service_account.ci.email}"
}
