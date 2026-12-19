output "cluster_name" {
  value = module.gke.cluster_name
}
output "registry_url" {
  value = module.registry.url
}
output "cloudsql_connection_name" {
  value = module.cloudsql.connection_name
}
output "workload_service_accounts" {
  value = module.iam.workload_emails
}
output "github_wif_provider" {
  value = module.iam.github_provider
}
output "ci_service_account" {
  value = module.iam.ci_service_account
}
