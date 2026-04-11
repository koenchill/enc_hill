# Clinical Safety Plan

## Intended Use

CH-EWS provides risk stratification to support — not replace — clinical judgment.
The system is intended for use by:
- Registered nurses on monitored inpatient floors
- Rapid Response Team members
- Hospitalists and attending physicians

## Failure Modes and Mitigations

| Failure Mode | Likelihood | Severity | Mitigation |
|-------------|-----------|---------|-----------|
| False positive alert storm | Medium | Medium | Alert burden SLO; per-unit threshold tuning |
| False negative (missed deterioration) | Low | High | Sensitivity gate at registry promotion; fallback rules |
| Stale prediction due to data lag | Low | High | Data freshness SLO; fallback to rule-based alerts |
| Model performance disparity in subgroup | Low | High | Subgroup fairness gate; quarterly fairness audit |
| Inference service outage | Very Low | High | Fallback policy; PagerDuty escalation; redundant pods |

## Clinical Override

Clinicians may always override or dismiss alerts. Alert dismissal rates are
monitored as a proxy for alert fatigue. Persistent high dismissal rates trigger
a threshold review with the clinical informatics lead.

## Incident Reporting

Any concern that CH-EWS contributed to a patient harm event must be reported
to the CMIO and ML Ops lead within 24 hours. The model is immediately placed
in shadow mode pending investigation.
