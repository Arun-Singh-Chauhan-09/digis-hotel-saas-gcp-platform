output "network_id" {
  value = google_compute_network.this.id
}
output "network_self_link" {
  value = google_compute_network.this.self_link
}
output "subnet_id" {
  value = google_compute_subnetwork.nodes.id
}
output "private_services_connection" {
  description = "Depend on this before creating Cloud SQL."
  value       = google_service_networking_connection.private_services.id
}
