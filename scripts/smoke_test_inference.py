#!/usr/bin/env python3
"""Smoke test the inference endpoint after deployment."""
import argparse
import json
import sys
import httpx

ENV_URLS = {
    "development": "http://localhost:8000",
    "staging":     "https://ews-staging.internal.cedarhill.org",
    "production":  "https://ews.internal.cedarhill.org",
}

SAMPLE_FEATURES = {
    "heart_rate_4h_mean": 88.0, "heart_rate_4h_slope": 0.2,
    "systolic_bp_4h_mean": 118.0, "spo2_4h_min": 95.0,
    "respiratory_rate_4h_mean": 18.0, "respiratory_rate_4h_slope": 0.1,
    "temperature_c_4h_max": 37.3, "heart_rate_24h_mean": 82.0,
    "heart_rate_24h_std": 6.0, "spo2_24h_min": 94.0,
    "wbc_latest": 9.5, "creatinine_latest": 1.1, "lactate_latest": 1.5,
    "hemoglobin_latest": 11.8, "bilirubin_latest": 1.0,
    "critical_lab_count_24h": 0, "any_critical_lab_4h": 0,
}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--env", default="development")
    args = p.parse_args()

    base_url = ENV_URLS[args.env]
    print(f"Smoke testing {base_url}...")

    health = httpx.get(f"{base_url}/health", timeout=5)
    assert health.status_code == 200, f"Health check failed: {health.status_code}"
    print(f"  /health: OK")

    pred = httpx.post(f"{base_url}/predict", json={
        "encounter_id": "SMOKE-TEST-ENC-001",
        "features": SAMPLE_FEATURES,
    }, timeout=10)
    assert pred.status_code == 200, f"Predict failed: {pred.status_code}"
    result = pred.json()
    assert 0 <= result["risk_score"] <= 1, f"Score out of range: {result['risk_score']}"
    assert result["risk_tier"] in ["high", "medium", "low"]
    print(f"  /predict: OK  score={result['risk_score']}  tier={result['risk_tier']}")
    print("Smoke test PASSED")
    sys.exit(0)
