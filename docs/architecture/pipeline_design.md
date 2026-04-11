# Pipeline Design — Cedar Hill Early Warning System

## Pipeline Stages

### Stage 1: Ingestion
- FHIR R4 connector polls the EHR every 10 minutes; change events also arrive via HL7 v2 MLLP listener
- All events are published to Kafka topics (`raw.*`)
- Schema validation occurs at the consumer before Bronze write

### Stage 2: Bronze (Raw)
- Immutable append-only Parquet, partitioned by source and date
- PHI is present — access restricted to data engineering role
- Retention: 7 years (HIPAA)
- Great Expectations suites validate each batch on arrival

### Stage 3: Silver (Validated, De-identified)
- Reads Bronze, applies range checks and quarantine logic
- PHI de-identification: Safe Harbor method (structured) + Presidio NLP (notes)
- Standardized units (temperature → Celsius, lab units → SI)

### Stage 4: Gold (Feature-Ready)
- Time-windowed vital aggregates (1h, 4h, 12h, 24h, 48h: mean, min, max, std, slope)
- Lab summary features (latest values, critical flag counts)
- Medication flag features (vasopressors, antibiotics, diuretics)
- NLP-derived features: acuity keywords, symptom counts

### Stage 5: Feature Store
- Gold datasets are materialized into Feast (offline: S3, online: Redis)
- Feature views enforce TTL and versioning
- Training retrieves point-in-time correct historical features from offline store
- Inference retrieves latest features from online store

### Stage 6: Model Training
- Triggered by retraining DAG or manually
- XGBoost + isotonic calibration; cross-validated; experiments tracked in MLflow
- Promotion requires passing all gates in `registry/promotion_policy.md`

### Stage 7: Inference
- Real-time: triggered by Kafka event → FastAPI service → Feast online store → prediction
- Batch: every 15 minutes for all active encounters (reconciliation and fallback)
- Shadow deployment active in staging; champion/challenger comparison logged

### Stage 8: Clinical Alert Delivery
- Risk scores mapped to tiers (high/medium/low) per `config/model_thresholds.yaml`
- Alert manager applies suppression rules and per-unit threshold overrides
- Alerts delivered to EHR worklist or pager per tier

### Stage 9: Outcome Monitoring
- Prediction-to-outcome join runs nightly
- Delayed AUROC, precision, recall computed at 4h/12h/24h windows
- SLO breaches trigger automated alerts and optionally the retraining DAG
