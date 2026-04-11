"""
Point-in-time correct feature retrieval for training dataset construction.
Prevents label leakage by ensuring features retrieved for each label_time
reflect only information available before that timestamp.
"""
from __future__ import annotations
import logging

import pandas as pd
from feast import FeatureStore

logger = logging.getLogger(__name__)


def build_training_dataset(
    label_df: pd.DataFrame,
    feature_views: list[str],
    feast_repo_path: str = ".",
) -> pd.DataFrame:
    """
    Retrieves point-in-time correct features from the Feast offline store
    for each (encounter_id, label_time) pair in label_df.

    Parameters
    ----------
    label_df      : must contain columns [encounter_id, label_time, label_*]
    feature_views : list of feature view names to retrieve
    feast_repo_path: path to feature_store.yaml

    Returns
    -------
    DataFrame with features + labels, ready for model training.
    """
    store = FeatureStore(repo_path=feast_repo_path)

    entity_df = label_df[["encounter_id", "label_time"]].rename(
        columns={"label_time": "event_timestamp"}
    )

    feature_refs = [
        f"{fv}:*" for fv in feature_views
    ]
    logger.info("fetching_training_features", n_rows=len(entity_df), views=feature_views)

    features = store.get_historical_features(
        entity_df=entity_df,
        features=feature_refs,
    ).to_df()

    # Join back label columns
    result = features.merge(
        label_df.drop(columns=["label_time"]),
        on="encounter_id",
        how="left",
    )
    logger.info("training_dataset_ready", rows=len(result), cols=len(result.columns))
    return result
