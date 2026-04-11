# Model Rollback Runbook

## When to Execute

Initiate this runbook when any SLO breach is confirmed per `promotion_policy.md`
or when a patient safety concern is raised by clinical staff.

## Steps

### 1. Confirm the Breach (< 5 min)
- [ ] Pull current SLO dashboard: `monitoring/slo/`
- [ ] Confirm breach is sustained (not a transient data quality issue)
- [ ] Page on-call ML engineer and clinical informatics lead

### 2. Freeze New Predictions (< 2 min)
```bash
# Set inference service to fallback mode (rule-based alerts only)
kubectl set env deployment/ews-inference MODEL_ALIAS=fallback
kubectl rollout status deployment/ews-inference
```

### 3. Identify Previous Champion
```bash
# Find the last Production model version
python scripts/get_previous_champion.py --model-name ch_ews_12h
# Note the version number and run_id
```

### 4. Revert Model Alias
```bash
python scripts/rollback_model.py \
  --model-name ch_ews_12h \
  --target-version <PREVIOUS_VERSION>
```

### 5. Re-enable Predictions
```bash
kubectl set env deployment/ews-inference MODEL_ALIAS=champion
kubectl rollout status deployment/ews-inference
```

### 6. Verify Recovery
- [ ] Confirm predictions are flowing (check `monitoring/slo/` dashboard)
- [ ] Verify alert volume returns to expected range
- [ ] Notify clinical operations lead

### 7. Post-Incident
- [ ] File incident report in `docs/incidents/`
- [ ] Root-cause analysis within 48 hours
- [ ] Update rollback test schedule

## Testing This Runbook

This rollback procedure must be tested in staging every 90 days.
Log test results in `docs/operations/rollback_test_log.md`.
