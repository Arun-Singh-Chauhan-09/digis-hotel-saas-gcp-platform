variable "project_id" {
  type = string
}
variable "region" {
  type = string
}
variable "name" {
  type    = string
  default = "hotel"
}
variable "labels" {
  type    = map(string)
  default = {}
}
