variable "project_id" {
  type = string
}
variable "topic_name" {
  type    = string
  default = "pms-events"
}
variable "labels" {
  type    = map(string)
  default = {}
}
