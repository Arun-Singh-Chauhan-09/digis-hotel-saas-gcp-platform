# On-call

## Rotation
- Weekly, primary + secondary, handover Monday 10:00 CET with a 15-minute review of
  last week's alerts. Nobody is primary two weeks in a row.
- The lead is in the rotation too.
- Compensated according to company policy; time off the morning after a night page.

## Severities
| Severity | Example | Response | Who |
|---|---|---|---|
| **page** | Error/latency fast burn, worker down, sync lag > 5 min | Acknowledge in 15 min, 24/7 | Primary, then secondary after 15 min |
| **ticket** | Slow burn, dead letters, pool saturated, tenant throttled | Next working day | Team queue |

Every page must be actionable and link a runbook. A page nobody had to act on is a bug
in the alert: fix it in the weekly review.

## During an incident
1. Acknowledge. One person is incident lead; for anything over 30 minutes the lead hands
   communication to someone else.
2. Mitigate first (roll back, scale, fail over), diagnose second.
3. Tell the CTO / support for anything hotels can see; status updates every 30 minutes.

## Handover checklist
- Open incidents and tickets, silenced alerts (with expiry), risky changes planned this week.
