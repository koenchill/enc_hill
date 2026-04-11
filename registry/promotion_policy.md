# Model Promotion Policy

All model candidates must satisfy every gate below before being promoted to
the `Production` stage in MLflow. Gates are enforced by `.github/workflows/model_gate.yml`.

## Automated Gates (CI-enforced)

| Gate | Threshold | Metric Source |
|------|-----------|---------------|
| AUROC (cross-validation) | ≥ 0.80 | `metrics.json` |
| Brier Score | ≤ 0.12 | `metrics.json` |
| Expected Calibration Error (ECE) | ≤ 0.05 | `metrics.json` |
| Sensitivity at high-risk tier | ≥ 0.75 | `metrics.json` |
| Subgroup AUROC floor (all subgroups) | ≥ 0.75 | `fairness_report.json` |
| Subgroup disparity ratio | ≤ 1.20 | `fairness_report.json` |
| All data contract tests | Pass | CI test report |
| All model behavioral tests | Pass | CI test report |

## Human Sign-Off Required (see `review_checklist.md`)

- Clinical informatics lead review of fairness report
- Model card completed and approved
- Operational runbook updated
- Staging shadow deployment completed (≥ 72 hours, ≥ 500 predictions)

## Rollback Trigger

If any of the following SLO breaches are detected in production, the on-call
ML engineer initiates the rollback procedure in `rollback_runbook.md`:

- 5-day rolling AUROC < 0.75
- Alert precision (PPV) < 0.30 over 48-hour window
- Alert burden > 3 per bed per day on any unit
- Data freshness lag > 20 minutes for ≥ 30 consecutive minutes
