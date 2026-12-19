variable "project_id" {
  type = string
}
variable "env" {
  type = string
  validation {
    condition     = contains(["dev", "prod"], var.env)
    error_message = "env must be dev or prod."
  }
}
variable "region" {
  type = string
}
variable "zone" {
  type = string
}
variable "billing_account" {
  type = string
}
variable "github_repository" {
  type = string
}
variable "github_repository_id" {
  type = string
}
variable "github_owner_id" {
  type = string
}
variable "rbac_security_group" {
  type = string
}
variable "authorized_networks" {
  type = list(object({
    name = string
    cidr = string
  }))
}
variable "apps_spot" {
  type = bool
}
variable "apps_min_nodes" {
  type = number
}
variable "apps_max_nodes" {
  type = number
}
variable "db_tier" {
  type = string
}
variable "db_high_availability" {
  type = bool
}
variable "db_point_in_time_recovery" {
  type = bool
}
variable "db_max_connections" {
  type = number
}
variable "monthly_budget_eur" {
  type = number
}
variable "deletion_protection" {
  type = bool
}
variable "labels" {
  type    = map(string)
  default = {}
}
