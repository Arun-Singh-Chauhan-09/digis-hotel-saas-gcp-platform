# Secret containers only. Values are added out of band (gcloud secrets versions add),
# so they never appear in Terraform state or in git. External Secrets syncs them into
# the cluster.

resource "google_secret_manager_secret" "this" {
  for_each  = var.secrets
  project   = var.project_id
  secret_id = each.key
  labels    = var.labels

  replication {
    user_managed {
      replicas {
        location = var.region
      }
    }
  }
}

resource "google_secret_manager_secret_iam_member" "accessor" {
  for_each = { for pair in flatten([
    for s, readers in var.secrets : [for r in readers : { key = "${s}-${r}", secret = s, reader = r }]
  ]) : pair.key => pair }
  project   = var.project_id
  secret_id = google_secret_manager_secret.this[each.value.secret].secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${each.value.reader}"
}
