variable "project_id" {
  type = string
}
variable "region" {
  type    = string
  default = "europe-west1"
}
variable "zone" {
  type    = string
  default = "europe-west1-b"
}
variable "billing_account" {
  type = string
}
variable "github_repository" {
  type    = string
  default = "Arun-Singh-Chauhan-09/digis-hotel-saas-gcp-platform"
}
variable "github_repository_id" {
  type    = string
  default = "1503626977"
}
variable "github_owner_id" {
  type    = string
  default = "26870450"
}
variable "rbac_security_group" {
  type        = string
  description = "gke-security-groups@<your-domain>"
}
variable "authorized_networks" {
  type = list(object({
    name = string
    cidr = string
  }))
}
