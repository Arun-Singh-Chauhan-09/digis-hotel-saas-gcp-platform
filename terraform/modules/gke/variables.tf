variable "project_id" {
  type = string
}
variable "name" {
  type = string
}
variable "zone" {
  type        = string
  description = "A zonal cluster: the free tier covers its control-plane fee."
}
variable "network_id" {
  type = string
}
variable "subnet_id" {
  type = string
}
variable "master_cidr" {
  type    = string
  default = "172.16.0.0/28"
}
variable "authorized_networks" {
  type = list(object({
    name = string
    cidr = string
  }))
  description = "CIDRs allowed to reach the control plane (office/VPN). Never 0.0.0.0/0."
  validation {
    condition     = alltrue([for n in var.authorized_networks : n.cidr != "0.0.0.0/0"])
    error_message = "The control plane must not be open to the whole internet."
  }
}
variable "rbac_security_group" {
  type        = string
  description = "gke-security-groups@<your-domain>: parent Google Group for Kubernetes RBAC."
}
variable "system_machine_type" {
  type    = string
  default = "e2-standard-2"
}
variable "apps_machine_type" {
  type    = string
  default = "e2-standard-4"
}
variable "apps_spot" {
  type    = bool
  default = true
}
variable "apps_min_nodes" {
  type    = number
  default = 0
}
variable "apps_max_nodes" {
  type    = number
  default = 4
}
variable "deletion_protection" {
  type    = bool
  default = true
}
variable "labels" {
  type    = map(string)
  default = {}
}
