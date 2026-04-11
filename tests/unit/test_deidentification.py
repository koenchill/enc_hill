"""Unit tests for PHI de-identification pipeline."""
import os
import pytest

os.environ["PHI_HMAC_SALT"] = "test-salt-not-for-production"

from etl.phi_deidentification.deidentify import deidentify_record, scrub_note_text


def test_deidentify_removes_mrn():
    record = {"patient_mrn": "MRN123456", "heart_rate": 78.0, "event_id": "EVT001"}
    result = deidentify_record(record, "vitals")
    assert result["patient_mrn"] != "MRN123456"
    assert result["patient_mrn"].startswith("PSE-")


def test_deidentify_preserves_clinical_values():
    record = {"patient_mrn": "MRN999", "heart_rate": 85.5, "spo2": 97.0, "event_id": "E1"}
    result = deidentify_record(record, "vitals")
    assert result["heart_rate"] == 85.5
    assert result["spo2"] == 97.0


def test_deidentify_marks_record():
    record = {"patient_mrn": "MRN1", "event_id": "E1"}
    result = deidentify_record(record, "vitals")
    assert result["_deidentified"] is True


def test_scrub_note_removes_name():
    text = "Patient John Smith was seen today for shortness of breath."
    scrubbed = scrub_note_text(text)
    assert "John Smith" not in scrubbed


def test_scrub_note_preserves_clinical_content():
    text = "Patient presented with SpO2 of 88% and respiratory rate of 28."
    scrubbed = scrub_note_text(text)
    assert "88%" in scrubbed or "88" in scrubbed
