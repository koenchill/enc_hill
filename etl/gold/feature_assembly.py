"""
Gold layer — assembles feature-ready datasets from Silver.
Produces time-windowed aggregates per encounter ready for Feature Store ingestion.
"""
from __future__ import annotations
import logging
from typing import Sequence

import pandas as pd

logger = logging.getLogger(__name__)

AGG_WINDOWS_H = [1, 4, 12, 24, 48]

VITAL_COLS = ["heart_rate", "systolic_bp", "diastolic_bp",
              "respiratory_rate", "spo2", "temperature_c"]


def compute_vital_aggregates(vitals: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    """
    For each encounter, compute mean/min/max/std and trend slope
    over each aggregation window ending at `as_of`.
    Returns one row per encounter.
    """
    results = []
    vitals["timestamp_dt"] = pd.to_datetime(vitals["timestamp_utc"], unit="ms", utc=True)

    for enc_id, grp in vitals.groupby("encounter_id"):
        row: dict = {"encounter_id": enc_id}
        for hours in AGG_WINDOWS_H:
            window_start = as_of - pd.Timedelta(hours=hours)
            w = grp[grp["timestamp_dt"] >= window_start]
            for col in VITAL_COLS:
                if col not in w.columns:
                    continue
                series = w[col].dropna()
                prefix = f"{col}_{hours}h"
                row[f"{prefix}_mean"] = series.mean()
                row[f"{prefix}_min"]  = series.min()
                row[f"{prefix}_max"]  = series.max()
                row[f"{prefix}_std"]  = series.std()
                row[f"{prefix}_count"] = len(series)
                # Linear trend slope (positive = worsening for most vitals)
                if len(series) >= 3:
                    x = (w.loc[series.index, "timestamp_dt"]
                           .astype("int64") / 1e9)  # epoch seconds
                    row[f"{prefix}_slope"] = (
                        pd.Series(series.values).corr(pd.Series((x - x.mean()).values))
                        * series.std() / (x.std() + 1e-9)
                    )
                else:
                    row[f"{prefix}_slope"] = float("nan")
        results.append(row)

    return pd.DataFrame(results)
