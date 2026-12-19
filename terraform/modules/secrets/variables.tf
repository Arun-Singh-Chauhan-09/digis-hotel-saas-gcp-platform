variable "project_id" {
  type = string
}
variable "region" {
  type = string
}
variable "secrets" {
  type        = map(list(string))
  description = "secret_id -> emails of the service accounts allowed to read it."
}
variable "labels" {
  type    = map(string)
  default = {}
}
