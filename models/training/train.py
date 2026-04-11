"""
Model training entry point for CH-EWS deterioration predictor.
Logs all artifacts, metrics, and parameters to MLflow.
"""
from __future__ import annotations
import logging
import os

import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.calibration import CalibratedClassifierCV
import xgboost as xgb

logger = logging.getLogger(__name__)


def train(
    X: pd.DataFrame,
    y: pd.Series,
    label_window_hours: int = 12,
    n_folds: int = 5,
    run_name: str | None = None,
) -> str:
    """Train, cross-validate, calibrate, and register model. Returns MLflow run_id."""
    mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
    mlflow.set_experiment(os.getenv("MLFLOW_EXPERIMENT_NAME", "ch-ews-deterioration"))

    params = {
        "n_estimators": 500,
        "max_depth": 6,
        "learning_rate": 0.05,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "min_child_weight": 10,
        "scale_pos_weight": (y == 0).sum() / max((y == 1).sum(), 1),
        "eval_metric": "auc",
        "use_label_encoder": False,
    }

    with mlflow.start_run(run_name=run_name or f"ews_{label_window_hours}h"):
        mlflow.log_params(params)
        mlflow.log_param("label_window_hours", label_window_hours)
        mlflow.log_param("n_training_samples", len(X))
        mlflow.log_param("positive_rate", round(float(y.mean()), 4))

        cv = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=42)
        oof_proba = np.zeros(len(X))

        for fold, (train_idx, val_idx) in enumerate(cv.split(X, y)):
            X_tr, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_tr, y_val = y.iloc[train_idx], y.iloc[val_idx]
            model = xgb.XGBClassifier(**params)
            model.fit(X_tr, y_tr, eval_set=[(X_val, y_val)], verbose=False)
            oof_proba[val_idx] = model.predict_proba(X_val)[:, 1]
            fold_auc = roc_auc_score(y_val, oof_proba[val_idx])
            mlflow.log_metric(f"fold_{fold}_auroc", fold_auc)

        oof_auroc  = roc_auc_score(y, oof_proba)
        oof_brier  = brier_score_loss(y, oof_proba)
        mlflow.log_metric("cv_auroc",  oof_auroc)
        mlflow.log_metric("cv_brier",  oof_brier)
        logger.info("cv_complete", auroc=round(oof_auroc, 4), brier=round(oof_brier, 4))

        # Final model on full training set + isotonic calibration
        base_model = xgb.XGBClassifier(**params)
        base_model.fit(X, y)
        calibrated = CalibratedClassifierCV(base_model, cv="prefit", method="isotonic")
        calibrated.fit(X, y)

        mlflow.sklearn.log_model(
            calibrated,
            artifact_path="model",
            registered_model_name=f"ch_ews_{label_window_hours}h",
        )
        run_id = mlflow.active_run().info.run_id
        logger.info("model_logged", run_id=run_id)
        return run_id
