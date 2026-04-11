"""
Feast feature group definitions for CH-EWS.
Run `feast apply` from the repo root to register these with the feature store.
"""
from datetime import timedelta
from feast import Entity, FeatureView, Field, FileSource, ValueType
from feast.types import Float32, Int64, String

# ── Entities ──────────────────────────────────────────────────────────────────
encounter = Entity(
    name="encounter_id",
    value_type=ValueType.STRING,
    description="Unique hospital encounter identifier (de-identified)",
)

# ── Sources ───────────────────────────────────────────────────────────────────
vitals_source = FileSource(
    path="s3://cedarhill-datalake/gold/vitals_aggregated/",
    timestamp_field="feature_timestamp",
)

labs_source = FileSource(
    path="s3://cedarhill-datalake/gold/labs_aggregated/",
    timestamp_field="feature_timestamp",
)

# ── Feature Views ─────────────────────────────────────────────────────────────
vitals_fv = FeatureView(
    name="vitals_features",
    entities=[encounter],
    ttl=timedelta(hours=72),
    schema=[
        Field(name="heart_rate_4h_mean",      dtype=Float32),
        Field(name="heart_rate_4h_slope",      dtype=Float32),
        Field(name="systolic_bp_4h_mean",      dtype=Float32),
        Field(name="spo2_4h_min",              dtype=Float32),
        Field(name="respiratory_rate_4h_mean", dtype=Float32),
        Field(name="respiratory_rate_4h_slope",dtype=Float32),
        Field(name="temperature_c_4h_max",     dtype=Float32),
        Field(name="heart_rate_24h_mean",      dtype=Float32),
        Field(name="heart_rate_24h_std",       dtype=Float32),
        Field(name="spo2_24h_min",             dtype=Float32),
    ],
    online=True,
    source=vitals_source,
)

labs_fv = FeatureView(
    name="labs_features",
    entities=[encounter],
    ttl=timedelta(hours=72),
    schema=[
        Field(name="wbc_latest",               dtype=Float32),
        Field(name="creatinine_latest",        dtype=Float32),
        Field(name="lactate_latest",           dtype=Float32),
        Field(name="hemoglobin_latest",        dtype=Float32),
        Field(name="bilirubin_latest",         dtype=Float32),
        Field(name="critical_lab_count_24h",   dtype=Int64),
        Field(name="any_critical_lab_4h",      dtype=Int64),
    ],
    online=True,
    source=labs_source,
)
