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
variable "authorized_networks" {
  type = list(object({
    name = string
    cidr = string
  }))
}
