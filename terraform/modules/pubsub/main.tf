# PMS event queue with retries, backoff and a dead-letter topic.
# The worker dead-letters after 5 attempts itself (works the same on the emulator);
# Pub/Sub's own policy at 10 attempts is the safety net (docs/adr/0002-pubsub-dead-lettering.md).

data "google_project" "this" {
  project_id = var.project_id
}

locals {
  pubsub_agent = "serviceAccount:service-${data.google_project.this.number}@gcp-sa-pubsub.iam.gserviceaccount.com"
}

resource "google_pubsub_topic" "events" {
  # checkov:skip=CKV_GCP_83: Messages carry IDs and versions, not guest PII; Google-managed encryption is sufficient. CMEK is a one-line change if a customer contract requires it.
  project                    = var.project_id
  name                       = var.topic_name
  labels                     = var.labels
  message_retention_duration = "86400s"
}

resource "google_pubsub_topic" "dlq" {
  # checkov:skip=CKV_GCP_83: Same payload as the main topic; see above.
  project                    = var.project_id
  name                       = "${var.topic_name}-dlq"
  labels                     = var.labels
  message_retention_duration = "604800s"
}

resource "google_pubsub_subscription" "sync" {
  project                    = var.project_id
  name                       = "${var.topic_name}-sync"
  topic                      = google_pubsub_topic.events.id
  ack_deadline_seconds       = 60
  message_retention_duration = "604800s"
  labels                     = var.labels

  expiration_policy {
    ttl = ""
  }

  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }

  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.dlq.id
    max_delivery_attempts = 10
  }
}

resource "google_pubsub_subscription" "dlq" {
  project                    = var.project_id
  name                       = "${var.topic_name}-dlq-sub"
  topic                      = google_pubsub_topic.dlq.id
  ack_deadline_seconds       = 60
  message_retention_duration = "604800s"
  labels                     = var.labels

  expiration_policy {
    ttl = ""
  }
}

# Pub/Sub's service agent needs these two grants for dead-lettering to work.
resource "google_pubsub_topic_iam_member" "agent_publishes_dlq" {
  project = var.project_id
  topic   = google_pubsub_topic.dlq.name
  role    = "roles/pubsub.publisher"
  member  = local.pubsub_agent
}

resource "google_pubsub_subscription_iam_member" "agent_subscribes_sync" {
  project      = var.project_id
  subscription = google_pubsub_subscription.sync.name
  role         = "roles/pubsub.subscriber"
  member       = local.pubsub_agent
}
