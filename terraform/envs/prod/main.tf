# prod: on-demand app nodes, HA Postgres with point-in-time recovery.
module "platform" {
  source               = "../../modules/platform"
  env                  = "prod"
  project_id           = var.project_id
  region               = var.region
  zone                 = var.zone
  billing_account      = var.billing_account
  github_repository    = var.github_repository
  github_repository_id = var.github_repository_id
  github_owner_id      = var.github_owner_id
  rbac_security_group  = var.rbac_security_group
  authorized_networks  = var.authorized_networks

  apps_spot      = false
  apps_min_nodes = 2
  apps_max_nodes = 8

  db_tier                   = "db-custom-2-7680"
  db_high_availability      = true
  db_point_in_time_recovery = true
  db_max_connections        = 200

  monthly_budget_eur  = 1500
  deletion_protection = true
}
