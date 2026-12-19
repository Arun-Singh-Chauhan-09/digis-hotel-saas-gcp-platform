variable "project_id" {
  type = string
}
variable "region" {
  type = string
}
variable "name" {
  type = string
}
variable "k8s_namespace" {
  type    = string
  default = "hotel"
}
variable "workloads" {
  type = map(object({
    k8s_service_account = string
    k8s_namespace       = optional(string)
    cloudsql            = bool
    publish_topics      = list(string)
    subscriptions       = list(string)
  }))
}
variable "github_repository" {
  type        = string
  description = "owner/repo allowed to federate into GCP."
}
variable "github_repository_id" {
  type        = string
  description = "Numeric GitHub repository ID (gh api repos/OWNER/REPO --jq .id)."
}
variable "github_owner_id" {
  type        = string
  description = "Numeric GitHub owner ID (gh api repos/OWNER/REPO --jq .owner.id)."
}
variable "registry_repository_id" {
  type = string
}
