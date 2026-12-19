# dev: cheapest shape that still behaves like prod.
module "platform" {
  source               = "../../modules/platform"
  env                  = "dev"
  project_id           = var.project_id
  region               = var.region
  zone                 = var.zone
  billing_account      = var.billing_account
  github_repository    = var.github_repository
  github_repository_id = var.github_repository_id
  github_owner_id      = var.github_owner_id
  rbac_security_group  = var.rbac_security_group
  authorized_networks  = var.authorized_networks

  apps_spot      = true # ~60-90% cheaper; pods tolerate eviction via PDBs and retries
  apps_min_nodes = 0    # scales to zero overnight with the nightly scale-down job
  apps_max_nodes = 3

  db_tier                   = "db-f1-micro"
  db_high_availability      = false
  db_point_in_time_recovery = false
  db_max_connections        = 50

  monthly_budget_eur  = 200
  deletion_protection = false
}
