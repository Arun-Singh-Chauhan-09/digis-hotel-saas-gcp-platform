output "topic" {
  value = google_pubsub_topic.events.name
}
output "dlq_topic" {
  value = google_pubsub_topic.dlq.name
}
output "subscription" {
  value = google_pubsub_subscription.sync.name
}
output "dlq_subscription" {
  value = google_pubsub_subscription.dlq.name
}
