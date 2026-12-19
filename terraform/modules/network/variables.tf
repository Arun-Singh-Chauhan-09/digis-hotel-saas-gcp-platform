variable "project_id" {
  type = string
}
variable "region" {
  type = string
}
variable "name" {
  type        = string
  description = "Prefix for resource names, e.g. hotel-dev."
}
variable "nodes_cidr" {
  type    = string
  default = "10.10.0.0/20"
}
variable "pods_cidr" {
  type    = string
  default = "10.20.0.0/16"
}
variable "services_cidr" {
  type    = string
  default = "10.30.0.0/20"
}
variable "flow_log_sampling" {
  type    = number
  default = 0.1
}
