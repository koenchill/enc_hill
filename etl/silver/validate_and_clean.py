"""
Silver layer — reads Bronze Parquet, applies GE validation,
runs PHI de-identification, standardizes units, and writes Silver Parquet.
Any records failing validation are quarantined to silver/quarantine/.
"""
from __future__ import annotations
import logging

import pandas as pd

from etl.phi_deidentification.deidentify import deidentify_record, scrub_note_text
from config.loader import load_config

logger = logging.getLogger(__name__)
cfg = load_config()


def process_vitals_batch(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (clean_df, quarantine_df)."""
    # Range checks
    valid = (
        df["heart_rate"].between(0, 300) &
        df["spo2"].between(50, 100) &
        df["respiratory_rate"].between(0, 80) &
        df["event_id"].notna() &
        df["patient_mrn"].notna()
    )
    clean = df[valid].copy()
    quarantine = df[~valid].copy()

    # Temperature: convert F to C if clearly in Fahrenheit range
    if "temperature_c" in clean.columns:
        f_mask = clean["temperature_c"] > 45
        clean.loc[f_mask, "temperature_c"] = (clean.loc[f_mask, "temperature_c"] - 32) * 5 / 9

    # De-identify
    clean = pd.DataFrame([
        deidentify_record(row, "vitals") for row in clean.to_dict("records")
    ])
    return clean, quarantine


def process_notes_batch(df: pd.DataFrame) -> pd.DataFrame:
    """Scrub PHI from note_text and apply Safe Harbor to structured fields."""
    df = df.copy()
    df["note_text"] = df["note_text"].apply(
        lambda t: scrub_note_text(t) if isinstance(t, str) else t
    )
    df = pd.DataFrame([
        deidentify_record(row, "notes") for row in df.to_dict("records")
    ])
    return df
