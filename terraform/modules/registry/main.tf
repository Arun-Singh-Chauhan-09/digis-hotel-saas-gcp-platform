resource "google_artifact_registry_repository" "images" {
  # checkov:skip=CKV_GCP_84: Container images hold no customer data; Google-managed encryption is sufficient and avoids KMS key cost and rotation overhead.
  project       = var.project_id
  location      = var.region
  repository_id = var.name
  format        = "DOCKER"
  labels        = var.labels

  docker_config {
    immutable_tags = true
  }

  # Storage is billed per GB: keep the last 10 versions, drop untagged layers after a week.
  cleanup_policy_dry_run = false
  cleanup_policies {
    id     = "keep-recent"
    action = "KEEP"
    most_recent_versions {
      keep_count = 10
    }
  }
  cleanup_policies {
    id     = "delete-untagged"
    action = "DELETE"
    condition {
      tag_state  = "UNTAGGED"
      older_than = "604800s"
    }
  }
}
