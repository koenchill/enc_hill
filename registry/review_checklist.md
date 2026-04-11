# Model Promotion Review Checklist

Complete this checklist before promoting any model to Production.
Obtain sign-offs from all required reviewers.

## Technical Review (ML Engineer)

- [ ] All CI gates passed (see `promotion_policy.md`)
- [ ] Cross-validation metrics reviewed and explainable
- [ ] SHAP feature importance reviewed — no clinically implausible drivers
- [ ] Calibration curve visually inspected
- [ ] Model card completed: `registry/model_cards/<run_id>.md`
- [ ] Feature version recorded in model registry entry
- [ ] Training dataset version (DVC tag or Delta snapshot) recorded

## Fairness Review (Clinical Informatics)

- [ ] Subgroup fairness report reviewed: `models/evaluation/fairness/`
- [ ] No clinically unacceptable performance disparities
- [ ] Label definition confirmed with clinical subject matter experts
- [ ] Exclusion criteria reviewed and appropriate

## Staging Validation (ML Ops)

- [ ] Shadow deployment completed: ≥ 72 hours, ≥ 500 predictions
- [ ] Score distribution compared to champion model
- [ ] No unexpected alert burden increase in shadow mode
- [ ] Latency SLO met: p99 < 5 seconds

## Clinical Sign-Off

- [ ] Clinical informatics lead: ___________________ Date: _________
- [ ] Chief Medical Informatics Officer (for major version changes): ___________

## Operations Readiness

- [ ] On-call runbook updated
- [ ] Rollback procedure tested in staging within last 90 days
- [ ] Monitoring dashboards updated with new model version baseline

## Approval

Approved by: ___________________  Role: _______________ Date: _________
