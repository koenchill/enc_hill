# Model Card — CH-EWS Deterioration Predictor

**Model Name:** ch_ews_{label_window}h  
**Version:** {version}  
**MLflow Run ID:** {run_id}  
**Training Date:** {date}  
**Feature Version:** {feature_version}  
**Training Dataset Snapshot:** {dataset_tag}  

---

## Model Details

- **Architecture:** XGBoost with isotonic calibration
- **Label:** In-hospital deterioration (ICU transfer | RRT activation | mortality) within {label_window} hours
- **Features:** Vital sign aggregates, laboratory values, medication flags (see feature store)
- **Population:** Adult inpatients (≥18) on monitored floors; excludes ICU, comfort care, elective procedures

## Performance (Held-Out Test Set)

| Metric | Value |
|--------|-------|
| AUROC | {auroc} |
| Brier Score | {brier} |
| ECE | {ece} |
| Sensitivity at high-risk tier | {sensitivity} |
| PPV at high-risk tier | {ppv} |

## Fairness

| Subgroup | AUROC |
|----------|-------|
| Sex: M | {auroc_m} |
| Sex: F | {auroc_f} |
| Age: 18–59 | {auroc_adult} |
| Age: 60–79 | {auroc_senior} |
| Age: 80+ | {auroc_elderly} |

## Known Limitations

- Model performance degrades if clinical workflows change substantially (e.g., new charting templates)
- NLP features are derived from de-identified notes; PHI scrubbing may affect clinical signal
- Performance on patients with multiple comorbidities may differ from reported overall metrics

## Ethical Considerations

- Model output is decision support only; clinical judgment overrides at all times
- Alert thresholds are configured to limit alert fatigue (see `config/model_thresholds.yaml`)
- Model must not be used for staffing decisions or resource allocation

## Intended Use

In-hospital early warning system for clinical deterioration. Intended users: nurses,
rapid response teams, hospitalists. Output: risk score + tier flag in clinical work queue.
