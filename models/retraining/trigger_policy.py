"""
Retraining trigger policy.
Evaluates drift scores and outcome metrics; triggers retraining DAG if thresholds are breached.
Human approval gate is enforced via registry/review_checklist.md before production promotion.
"""
from __future__ import annotations
import logging

import yaml

logger = logging.getLogger(__name__)

with open("config/pipeline_config.yaml") as f:
    _CFG = yaml.safe_load(f)["retraining"]


def should_retrain(
    current_drift_score: float,
    baseline_auroc: float,
    current_auroc: float,
    new_labeled_events: int,
) -> tuple[bool, str]:
    """
    Returns (trigger_retrain: bool, reason: str).
    """
    if current_drift_score >= _CFG["drift_score_threshold"]:
        reason = f"Feature drift score {current_drift_score:.3f} >= threshold {_CFG['drift_score_threshold']}"
        logger.warning("retraining_triggered_drift", reason=reason)
        return True, reason

    auroc_drop = baseline_auroc - current_auroc
    if auroc_drop >= _CFG["outcome_auroc_degradation"]:
        reason = f"AUROC degradation {auroc_drop:.3f} >= threshold {_CFG['outcome_auroc_degradation']}"
        logger.warning("retraining_triggered_performance", reason=reason)
        return True, reason

    if new_labeled_events >= _CFG["min_new_labeled_events"]:
        reason = f"Sufficient new labeled events: {new_labeled_events}"
        logger.info("retraining_triggered_data_volume", reason=reason)
        return True, reason

    return False, "No trigger threshold breached"
