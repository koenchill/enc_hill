"""
Model evaluation — performance, calibration, threshold selection.
Outputs metrics dict consumed by the CI model gate.
"""
from __future__ import annotations
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    roc_auc_score, brier_score_loss, precision_recall_curve,
    average_precision_score, confusion_matrix,
)

logger = logging.getLogger(__name__)


def evaluate(
    y_true: np.ndarray,
    y_proba: np.ndarray,
    operating_threshold: float = 0.45,
    output_dir: str | None = None,
) -> dict:
    """Compute full evaluation metrics and optionally save to output_dir."""
    auroc  = float(roc_auc_score(y_true, y_proba))
    brier  = float(brier_score_loss(y_true, y_proba))
    ap     = float(average_precision_score(y_true, y_proba))

    # Calibration ECE
    prob_true, prob_pred = calibration_curve(y_true, y_proba, n_bins=10)
    ece = float(np.mean(np.abs(prob_true - prob_pred)))

    # Threshold-dependent
    y_pred = (y_proba >= operating_threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    sensitivity = tp / max(tp + fn, 1)
    specificity = tn / max(tn + fp, 1)
    ppv         = tp / max(tp + fp, 1)

    metrics = {
        "auroc":              auroc,
        "brier_score":        brier,
        "average_precision":  ap,
        "ece":                ece,
        "sensitivity":        sensitivity,
        "specificity":        specificity,
        "ppv":                ppv,
        "operating_threshold": operating_threshold,
        "n_samples":          int(len(y_true)),
        "prevalence":         float(y_true.mean()),
    }
    logger.info("evaluation_complete", **{k: round(v, 4) for k, v in metrics.items()
                                         if isinstance(v, float)})
    if output_dir:
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        with open(f"{output_dir}/metrics.json", "w") as f:
            json.dump(metrics, f, indent=2)
    return metrics
