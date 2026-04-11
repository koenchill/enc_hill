"""
Model behavioral tests — directional invariance.
A deteriorating vital pattern must produce a higher risk score than a normal pattern.
These tests run against a trained model artifact and are enforced in CI.
"""
import pytest
import numpy as np
import pandas as pd


NORMAL_VITALS = {
    "heart_rate_4h_mean": 78.0,  "heart_rate_4h_slope": 0.0,
    "systolic_bp_4h_mean": 122.0,"spo2_4h_min": 97.0,
    "respiratory_rate_4h_mean": 15.0, "respiratory_rate_4h_slope": 0.0,
    "temperature_c_4h_max": 37.1, "heart_rate_24h_mean": 76.0,
    "heart_rate_24h_std": 4.0,   "spo2_24h_min": 96.0,
    "wbc_latest": 8.0,           "creatinine_latest": 0.9,
    "lactate_latest": 1.2,       "hemoglobin_latest": 12.5,
    "bilirubin_latest": 0.8,     "critical_lab_count_24h": 0,
    "any_critical_lab_4h": 0,
}

DETERIORATING_VITALS = {
    **NORMAL_VITALS,
    "heart_rate_4h_mean": 118.0,
    "heart_rate_4h_slope": 0.8,
    "systolic_bp_4h_mean": 85.0,
    "spo2_4h_min": 88.0,
    "respiratory_rate_4h_mean": 26.0,
    "respiratory_rate_4h_slope": 1.2,
    "lactate_latest": 4.1,
    "critical_lab_count_24h": 2,
    "any_critical_lab_4h": 1,
}


@pytest.fixture(scope="module")
def model():
    """Load champion model from MLflow — skip test if not available."""
    try:
        import mlflow.pyfunc, os
        return mlflow.pyfunc.load_model(f"models:/ch_ews_12h@champion")
    except Exception:
        pytest.skip("Champion model not available in test environment")


def _score(model, vitals: dict) -> float:
    df = pd.DataFrame([vitals])
    return float(model.predict(df)[0])


def test_deteriorating_score_higher_than_normal(model):
    normal_score      = _score(model, NORMAL_VITALS)
    deteriorating_score = _score(model, DETERIORATING_VITALS)
    assert deteriorating_score > normal_score, (
        f"Deteriorating vitals must score higher: {deteriorating_score:.3f} vs {normal_score:.3f}"
    )


def test_low_spo2_increases_score(model):
    low_spo2 = {**NORMAL_VITALS, "spo2_4h_min": 85.0, "spo2_24h_min": 87.0}
    assert _score(model, low_spo2) > _score(model, NORMAL_VITALS)


def test_high_lactate_increases_score(model):
    high_lactate = {**NORMAL_VITALS, "lactate_latest": 5.0}
    assert _score(model, high_lactate) > _score(model, NORMAL_VITALS)


def test_score_bounded(model):
    for vitals in [NORMAL_VITALS, DETERIORATING_VITALS]:
        score = _score(model, vitals)
        assert 0.0 <= score <= 1.0, f"Score {score} outside [0,1]"
