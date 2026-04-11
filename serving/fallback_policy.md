# Fallback Policy — CH-EWS Inference Service

## When Fallback Activates

The inference service automatically switches to fallback mode when:
1. Model artifact fails to load at startup
2. `MODEL_ALIAS=fallback` is set by the rollback procedure
3. Three consecutive inference errors occur within 60 seconds (circuit breaker)
4. `/health` endpoint returns `model_loaded: false`

## Fallback Behavior

In fallback mode the service applies **rule-based alerting** derived from
established early warning score criteria:

| Trigger | Threshold | Alert Channel |
|---------|-----------|---------------|
| Respiratory rate | > 25 or < 8 | immediate_page |
| SpO2 | < 90% | immediate_page |
| Systolic BP | < 90 mmHg | immediate_page |
| Heart rate | > 130 or < 40 | immediate_page |
| Any two medium vital derangements | per NEWS2 criteria | worklist_flag |

## Clinical Notification

When fallback activates, the following notifications are sent automatically:
- Slack: `#ml-ops-alerts` channel
- Email: `ml-ops@cedarhill.org`
- PagerDuty: on-call ML engineer

## Recovery

Recovery from fallback to model-based scoring requires:
1. Manual confirmation by on-call ML engineer that model service is stable
2. Setting `MODEL_ALIAS=champion` and redeploying the inference pod
3. Monitoring alert volume for 15 minutes after recovery

## Testing

Fallback behavior must be tested during each staging deployment cycle.
Log results in `docs/operations/fallback_test_log.md`.
