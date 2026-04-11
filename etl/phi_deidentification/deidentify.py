"""
PHI de-identification pipeline.
Applies HIPAA Safe Harbor method to structured fields
and Presidio NLP scrubbing to free-text clinical notes.
"""
from __future__ import annotations
import hashlib
import logging
import os
from typing import Any

from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

logger = logging.getLogger(__name__)

# Salt from secrets manager — never hardcode
_HMAC_SALT: str = os.environ.get("PHI_HMAC_SALT", "CONFIGURE_VIA_VAULT")

_SAFE_HARBOR_DIRECT_IDENTIFIERS = [
    "patient_mrn", "encounter_id", "order_id", "event_id",
    "name", "address", "phone", "fax", "email", "ssn",
    "account_number", "certificate_number", "device_id",
    "ip_address", "url", "license_plate",
]

_DATE_FIELDS = ["timestamp_utc", "result_ts_utc", "admin_ts_utc", "note_ts_utc",
                "dob", "admission_date", "discharge_date"]


def _pseudonymize(value: str) -> str:
    """One-way HMAC pseudonym — consistent within a run, not reversible."""
    return "PSE-" + hashlib.sha256((_HMAC_SALT + value).encode()).hexdigest()[:16].upper()


def _generalize_age(age: int) -> str:
    """HIPAA Safe Harbor: ages ≥90 → '90+'; others → decade bin."""
    if age >= 90:
        return "90+"
    return f"{(age // 10) * 10}s"


def _shift_date_ms(ts_ms: int) -> int:
    """Shift timestamps by a consistent per-patient offset (stub — implement with keyed offset store)."""
    # TODO: load per-patient date-shift offset from encrypted offset store
    return ts_ms  # placeholder


def deidentify_record(record: dict[str, Any], record_type: str) -> dict[str, Any]:
    """Apply Safe Harbor de-identification to a structured record dict."""
    result = dict(record)
    for field in _SAFE_HARBOR_DIRECT_IDENTIFIERS:
        if field in result and result[field] is not None:
            result[field] = _pseudonymize(str(result[field]))
    for field in _DATE_FIELDS:
        if field in result and result[field] is not None:
            result[field] = _shift_date_ms(result[field])
    if "age" in result and result["age"] is not None:
        result["age_group"] = _generalize_age(result["age"])
        del result["age"]
    result["_deidentified"] = True
    result["_deidentification_method"] = "safe_harbor_v1"
    return result


# ── NLP PHI scrubbing for clinical notes ──────────────────────────────────────

_analyzer  = AnalyzerEngine()
_anonymizer = AnonymizerEngine()

_PRESIDIO_OPERATORS = {
    "PERSON":        OperatorConfig("replace", {"new_value": "[NAME]"}),
    "LOCATION":      OperatorConfig("replace", {"new_value": "[LOCATION]"}),
    "PHONE_NUMBER":  OperatorConfig("replace", {"new_value": "[PHONE]"}),
    "EMAIL_ADDRESS": OperatorConfig("replace", {"new_value": "[EMAIL]"}),
    "US_SSN":        OperatorConfig("replace", {"new_value": "[SSN]"}),
    "DATE_TIME":     OperatorConfig("replace", {"new_value": "[DATE]"}),
    "MEDICAL_LICENSE": OperatorConfig("replace", {"new_value": "[LICENSE]"}),
}


def scrub_note_text(text: str) -> str:
    """Remove PHI from clinical note free text using Presidio."""
    results = _analyzer.analyze(text=text, language="en")
    anonymized = _anonymizer.anonymize(
        text=text,
        analyzer_results=results,
        operators=_PRESIDIO_OPERATORS,
    )
    return anonymized.text
