terraform {
  required_version = ">= 1.6"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.20"
    }
  }
  # State lives in a versioned GCS bucket created once by hand (see terraform/README.md).
  # CI runs `terraform init -backend=false`, so no credentials are needed to validate.
  backend "gcs" {}
}

provider "google" {
  project = var.project_id
  region  = var.region
}
