output "workload_emails" {
  value = { for k, sa in google_service_account.workload : k => sa.email }
}
output "ci_service_account" {
  value = google_service_account.ci.email
}
output "github_provider" {
  description = "Set as the GCP_WIF_PROVIDER repository variable."
  value       = google_iam_workload_identity_pool_provider.github.name
}
