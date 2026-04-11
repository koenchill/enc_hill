"""Unit tests for label generation pipeline."""
import pytest
import pandas as pd
from datetime import datetime, timezone, timedelta
from features.labels.deterioration_labels import generate_labels


def _ts(hours_offset: int = 0) -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=hours_offset)


@pytest.fixture
def sample_data():
    encounters = pd.DataFrame([
        {"encounter_id": "ENC001", "admission_ts": _ts(-10), "unit": "3W", "exclusion_flags": []},
        {"encounter_id": "ENC002", "admission_ts": _ts(-8),  "unit": "4E", "exclusion_flags": []},
        {"encounter_id": "ENC003", "admission_ts": _ts(-6),  "unit": "3W", "exclusion_flags": ["already_in_icu"]},
    ])
    outcomes = pd.DataFrame([
        {"encounter_id": "ENC001", "event_type": "rapid_response", "event_ts": _ts(6)},
        {"encounter_id": "ENC002", "event_type": "icu_transfer",   "event_ts": _ts(20)},
    ])
    label_times = pd.DataFrame([
        {"encounter_id": "ENC001", "label_time": _ts(0)},
        {"encounter_id": "ENC002", "label_time": _ts(0)},
        {"encounter_id": "ENC003", "label_time": _ts(0)},
    ])
    return encounters, outcomes, label_times


def test_excluded_encounters_not_labeled(sample_data):
    encounters, outcomes, label_times = sample_data
    result = generate_labels(encounters, outcomes, label_times)
    assert "ENC003" not in result["encounter_id"].values


def test_label_correct_at_12h(sample_data):
    encounters, outcomes, label_times = sample_data
    result = generate_labels(encounters, outcomes, label_times)
    enc1 = result[result["encounter_id"] == "ENC001"].iloc[0]
    assert enc1["label_12h"] == 1    # RRT at 6h — within 12h window
    enc2 = result[result["encounter_id"] == "ENC002"].iloc[0]
    assert enc2["label_12h"] == 0    # ICU transfer at 20h — outside 12h window


def test_label_correct_at_24h(sample_data):
    encounters, outcomes, label_times = sample_data
    result = generate_labels(encounters, outcomes, label_times)
    enc2 = result[result["encounter_id"] == "ENC002"].iloc[0]
    assert enc2["label_24h"] == 1    # ICU transfer at 20h — within 24h window
