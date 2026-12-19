## What and why

## Risk
- [ ] Touches prod infrastructure (Terraform `envs/prod`) - plan attached below
- [ ] Changes an SLO, alert or runbook
- [ ] Changes DB pool size, replicas or max_connections (connection budget re-checked)

## How it was tested

## Rollback
<!-- git revert is the default. Anything that can't be reverted (data migrations, deleted resources)? -->
