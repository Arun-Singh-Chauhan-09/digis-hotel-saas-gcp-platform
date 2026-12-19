output "cluster_name" {
  value = google_container_cluster.this.name
}
output "workload_pool" {
  value = "${var.project_id}.svc.id.goog"
}
