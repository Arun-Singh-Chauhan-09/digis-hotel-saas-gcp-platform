# Terraform (GCP)

Validated in CI (`fmt`, `validate`, `tflint`, Checkov). **Not yet applied to a live GCP project.**

```
modules/
  platform/   composition used by both environments
  network/    VPC-native subnet, Cloud NAT, private service access
  gke/        zonal GKE Standard, private nodes, Workload Identity, Dataplane V2, Spot pool
  cloudsql/   Postgres 16, private IP, IAM database auth, pgaudit
  pubsub/     pms-events topic, retry policy, dead-letter topic + subscription
  registry/   Artifact Registry with immutable tags and cleanup policies
  iam/        per-workload GSAs, Workload Identity bindings, GitHub OIDC federation
  secrets/    Secret Manager containers (values added out of band)
  budget/     billing budget with 50/90/100% and forecast alerts
envs/
  dev/  prod/ same module, different sizes
```

## Applying it (when you have a project)

```bash
# once: a versioned bucket for state
gcloud storage buckets create gs://YOUR-STATE-BUCKET --location=europe-west1 \
  --uniform-bucket-level-access --public-access-prevention
gcloud storage buckets update gs://YOUR-STATE-BUCKET --versioning

cd envs/dev
cp terraform.tfvars.example terraform.tfvars        # fill in, never commit
cp backend.hcl.example backend.hcl
terraform init -backend-config=backend.hcl
terraform plan -out=plan.tfplan
terraform apply plan.tfplan

# secrets: values go straight to Secret Manager, never into state
printf '%s' "$(openssl rand -hex 32)" | gcloud secrets versions add pms-webhook-secret --data-file=-
```

Region is `europe-west1` (Belgium): EU data residency for guest data and one of the
cheaper EU regions.
