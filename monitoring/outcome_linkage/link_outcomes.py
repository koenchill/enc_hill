"""
Outcome linkage — joins historical predictions to observed clinical outcomes.
Computes delayed ground-truth metrics: AUROC, precision, recall at 4h/12h/24h windows.
Results feed into the SLO dashboard and retraining trigger policy.
"""
from __future__ import annotations
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.metrics import roc_auc_score, precision_score, recall_score

logger = logging.getLogger(__name__)

LOOKAHEAD_HOURS = [4, 12, 24]


def link_and_evaluate(
    predictions: pd.DataFrame,   # columns: encounter_id, prediction_ts, risk_score
    outcomes: pd.DataFrame,       # columns: encounter_id, event_type, event_ts
    output_dir: str,
    operating_threshold: float = 0.45,
) -> dict:
    """
    For each lookahead window, compute AUROC and threshold-dependent metrics.
    Returns metrics dict; writes to output_dir/outcome_metrics_{date}.json.
    """
    predictions = predictions.copy()
    predictions["prediction_ts"] = pd.to_datetime(predictions["prediction_ts"], utc=True)
    outcomes["event_ts"] = pd.to_datetime(outcomes["event_ts"], utc=True)

    result = {}
    for hours in LOOKAHEAD_HOURS:
        merged = predictions.merge(outcomes, on="encounter_id", how="left")
        merged["hours_to_event"] = (
            (merged["event_ts"] - merged["prediction_ts"]).dt.total_seconds() / 3600
        )
        merged[f"label_{hours}h"] = (
            (merged["hours_to_event"] > 0) & (merged["hours_to_event"] <= hours)
        ).astype(int)

        eval_df = merged.groupby("encounter_id").agg(
            risk_score=("risk_score", "max"),
            label=(f"label_{hours}h", "max"),
        ).reset_index()

        if eval_df["label"].nunique() < 2 or len(eval_df) < 50:
            logger.warning("outcome_eval_skipped", window_hours=hours, n=len(eval_df))
            continue

        auroc = float(roc_auc_score(eval_df["label"], eval_df["risk_score"]))
        y_pred = (eval_df["risk_score"] >= operating_threshold).astype(int)
        result[f"auroc_{hours}h"]     = auroc
        result[f"precision_{hours}h"] = float(precision_score(eval_df["label"], y_pred, zero_division=0))
        result[f"recall_{hours}h"]    = float(recall_score(eval_df["label"], y_pred, zero_division=0))
        result[f"n_predictions_{hours}h"] = len(eval_df)
        logger.info("outcome_metric", window_hours=hours, auroc=round(auroc, 4))

    result["evaluated_at"] = datetime.now(timezone.utc).isoformat()
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    with open(f"{output_dir}/outcome_metrics_{date_str}.json", "w") as f:
        json.dump(result, f, indent=2)
    return result
