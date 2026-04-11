"""Data contract tests — Bronze tier schema and freshness validation."""
import pytest
import pandas as pd
from data_contracts.validation.bronze_expectations import get_vitals_suite


def test_vitals_suite_has_required_expectations():
    suite = get_vitals_suite()
    types = {e.expectation_type for e in suite.expectations}
    assert "expect_column_values_to_not_be_null" in types
    assert "expect_column_values_to_be_between" in types


def test_synthetic_vitals_pass_bronze_expectations(synthetic_vitals_df):
    """Synthetic data must pass Bronze expectations (proves generator is schema-correct)."""
    df = synthetic_vitals_df
    assert df["event_id"].notna().all(), "event_id must never be null"
    assert df["patient_mrn"].notna().all(), "patient_mrn must never be null"
    assert df["heart_rate"].between(0, 300).all(), "heart_rate out of range"
    assert df["spo2"].between(50, 100).all(), "spo2 out of physiological range"
    assert df["respiratory_rate"].between(0, 80).all(), "resp_rate out of range"


def test_vitals_ingestion_ts_gte_event_ts(synthetic_vitals_df):
    df = synthetic_vitals_df
    assert (df["ingestion_ts_utc"] >= df["timestamp_utc"]).all(), (
        "Ingestion timestamp must be >= event timestamp (no future data)"
    )
