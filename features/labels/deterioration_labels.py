"""
Label generation pipeline for clinical deterioration.

Label definition:
  A patient deteriorates within lookahead_hours if ANY of the following
  outcome events occur after the label_time and within the lookahead window:
    - ICU transfer
    - Rapid Response Team (RRT) activation
    - Inpatient mortality

Exclusion criteria are applied BEFORE label assignment.
Label leakage is prevented by ensuring no feature data from after label_time
is used in training (enforced by point-in-time feature retrieval).
"""
from __future__ import annotations
import logging
from datetime import datetime, timezone

import pandas as pd

logger = logging.getLogger(__name__)

LOOKAHEAD_HOURS = [4, 12, 24]

EXCLUSION_FLAGS = ["already_in_icu", "comfort_care_only", "age_under_18", "elective_procedure"]


def generate_labels(
    encounters: pd.DataFrame,
    outcome_events: pd.DataFrame,
    label_times: pd.DataFrame,
) -> pd.DataFrame:
    """
    Parameters
    ----------
    encounters    : columns [encounter_id, admission_ts, unit, exclusion_flags (list)]
    outcome_events: columns [encounter_id, event_type, event_ts]
    label_times   : columns [encounter_id, label_time]  — one row per candidate label point

    Returns
    -------
    DataFrame with columns: encounter_id, label_time, label_4h, label_12h, label_24h
    """
    # Apply exclusion criteria
    excluded_ids = set(
        encounters.loc[
            encounters["exclusion_flags"].apply(
                lambda flags: any(f in flags for f in EXCLUSION_FLAGS)
            ),
            "encounter_id"
        ].tolist()
    )
    candidates = label_times[~label_times["encounter_id"].isin(excluded_ids)].copy()
    logger.info("label_generation", candidates=len(candidates), excluded=len(excluded_ids))

    # Merge outcome events
    merged = candidates.merge(
        outcome_events[outcome_events["event_type"].isin(
            ["icu_transfer", "rapid_response", "inpatient_mortality"]
        )],
        on="encounter_id",
        how="left",
    )
    merged["label_time"] = pd.to_datetime(merged["label_time"], utc=True)
    merged["event_ts"]   = pd.to_datetime(merged["event_ts"],   utc=True)
    merged["hours_to_event"] = (
        (merged["event_ts"] - merged["label_time"]).dt.total_seconds() / 3600
    )

    # Build one label column per lookahead window
    result = candidates.copy()
    for hours in LOOKAHEAD_HOURS:
        positive_ids = set(
            merged.loc[
                (merged["hours_to_event"] > 0) & (merged["hours_to_event"] <= hours),
                "encounter_id"
            ].tolist()
        )
        result[f"label_{hours}h"] = result["encounter_id"].isin(positive_ids).astype(int)
        n_pos = result[f"label_{hours}h"].sum()
        logger.info("label_stats", window_hours=hours, positive=n_pos,
                    prevalence=round(n_pos / len(result), 4))

    return result
