"""MLflow experiment and run management utilities."""
from __future__ import annotations
import os
import mlflow


def setup_tracking():
    mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
    exp_name = os.getenv("MLFLOW_EXPERIMENT_NAME", "ch-ews-deterioration")
    mlflow.set_experiment(exp_name)
    return exp_name


def get_champion_run_id(model_name: str) -> str | None:
    """Return the run_id of the current Production (champion) model version."""
    client = mlflow.tracking.MlflowClient()
    try:
        versions = client.get_latest_versions(model_name, stages=["Production"])
        return versions[0].run_id if versions else None
    except Exception:
        return None
