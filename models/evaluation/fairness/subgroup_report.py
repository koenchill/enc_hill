"""
Subgroup fairness evaluation.
Computes AUROC and sensitivity disaggregated by age_group, sex, race_ethnicity.
Flags disparity violations per config/model_thresholds.yaml.
"""
from __future__ import annotations
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

import yaml

logger = logging.getLogger(__name__)

with open("config/model_thresholds.yaml") as f:
    _THRESHOLDS = yaml.safe_load(f)["fairness"]

SUBGROUP_COLS = ["age_group", "sex", "race_ethnicity"]


def subgroup_auroc(
    eval_df: pd.DataFrame,  # must have: y_true, y_proba + subgroup cols
    output_dir: str | None = None,
) -> dict:
    """Returns dict of {subgroup_value: auroc} and raises if disparity threshold exceeded."""
    results = {}
    violations = []

    for col in SUBGROUP_COLS:
        if col not in eval_df.columns:
            logger.warning("subgroup_col_missing", col=col)
            continue
        col_results = {}
        for group, grp_df in eval_df.groupby(col):
            if grp_df["y_true"].nunique() < 2 or len(grp_df) < 30:
                logger.warning("subgroup_skipped", col=col, group=group, n=len(grp_df))
                continue
            auroc = float(roc_auc_score(grp_df["y_true"], grp_df["y_proba"]))
            col_results[str(group)] = auroc
            if auroc < _THRESHOLDS["subgroup_auroc_floor"]:
                violations.append(f"{col}={group}: AUROC {auroc:.3f} < floor {_THRESHOLDS['subgroup_auroc_floor']}")

        if col_results:
            max_auroc = max(col_results.values())
            min_auroc = min(col_results.values())
            ratio = max_auroc / max(min_auroc, 1e-6)
            if ratio > _THRESHOLDS["max_disparity_ratio"]:
                violations.append(f"{col}: disparity ratio {ratio:.3f} > {_THRESHOLDS['max_disparity_ratio']}")
        results[col] = col_results

    if output_dir:
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        with open(f"{output_dir}/fairness_report.json", "w") as f:
            json.dump({"subgroup_auroc": results, "violations": violations}, f, indent=2)

    if violations:
        logger.error("fairness_violations", violations=violations)
        raise ValueError(f"Fairness gate FAILED: {violations}")

    logger.info("fairness_gate_passed", groups_evaluated=sum(len(v) for v in results.values()))
    return results
