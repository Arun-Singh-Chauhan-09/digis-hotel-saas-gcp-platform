variable "project_id" {
  type = string
}
variable "region" {
  type = string
}
variable "name" {
  type = string
}
variable "network_self_link" {
  type = string
}
variable "private_services_connection" {
  type        = string
  description = "Passed only to order creation after the VPC peering exists."
}
variable "tier" {
  type    = string
  default = "db-f1-micro"
}
variable "high_availability" {
  type    = bool
  default = false
}
variable "disk_size_gb" {
  type    = number
  default = 10
}
variable "point_in_time_recovery" {
  type    = bool
  default = false
}
variable "retained_backups" {
  type    = number
  default = 7
}
variable "max_connections" {
  type        = number
  default     = 50
  description = "Must cover replicas x pool size of every client; the Helm chart checks this."
}
variable "database_name" {
  type    = string
  default = "hotel"
}
variable "iam_service_accounts" {
  type        = list(string)
  description = "Emails of the workload GSAs that may log in to the database."
}
variable "deletion_protection" {
  type    = bool
  default = true
}
variable "labels" {
  type    = map(string)
  default = {}
}
