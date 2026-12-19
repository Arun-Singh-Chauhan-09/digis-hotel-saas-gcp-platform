# Ways of working

## Changes
- Everything goes through a pull request; infra, CI and policy paths need a DevOps-team review (CODEOWNERS).
- Required checks: tests, Trivy, Terraform validate/tflint/Checkov, kubeconform, promtool.
- Prod Terraform: the plan is posted in the PR, applied by CI after merge, never from a laptop.
- Rollback is `git revert`. If a change can't be reverted (data migration, deleted
  resource), the PR says so and names the recovery path.

## Decisions
- Anything that is hard to undo or that the next engineer will ask "why?" about gets an
  ADR in the same PR. The CTO is a reviewer on ADRs that change cost or architecture.

## Time
- Roughly 20% of each sprint is reserved for toil reduction and reliability work, chosen
  from the on-call review and the error budget report.
- If an SLO's error budget is spent, feature releases to that service pause until the
  top reliability item is fixed. Agreed with product in advance, not argued during an incident.

## Reviews
- Review for correctness, security and operability (can on-call debug this at 3 am?), not style.
  Linters handle style.
