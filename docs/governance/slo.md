# Service Level Objectives

See `monitoring/slo/slo_definitions.yaml` for machine-readable definitions.

## Why SLOs Matter for Clinical AI

An early warning system that produces stale predictions or excessive false alarms
directly harms patient safety and clinician trust. The SLOs below are not arbitrary;
each threshold was chosen in consultation with clinical operations.

## SLO Summary

| SLO | Target | Consequence of Breach |
|-----|--------|-----------------------|
| Vital sign data freshness | ≤ 20 min lag | Auto-page on-call, consider fallback |
| Inference latency p99 | ≤ 5 seconds | Slack alert, ops investigation |
| Outcome AUROC (5-day rolling) | ≥ 0.75 | PagerDuty, rollback consideration |
| Alert precision (PPV) | ≥ 0.30 | Threshold review with clinical lead |
| Alert burden per bed per day | ≤ 3 | Threshold tightening, ops review |
| Bronze quarantine rate | ≤ 2% | ETL investigation, source contact |

## SLO Measurement

SLOs are measured continuously in `monitoring/slo/` and reported on the ML Ops dashboard.
Weekly SLO review is part of the standing ML Ops meeting.
