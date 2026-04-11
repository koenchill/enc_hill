"""
Local dry-run — executes one cycle of the pipeline using synthetic data.
Useful for development and CI smoke tests without a live EHR connection.
"""
import logging
import os
import sys

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
logger = logging.getLogger("dry_run")

os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("DATA_LAKE_BRONZE_PATH", "/tmp/ch_ews_dry_run/bronze")
os.environ.setdefault("DATA_LAKE_SILVER_PATH", "/tmp/ch_ews_dry_run/silver")
os.environ.setdefault("DATA_LAKE_GOLD_PATH",   "/tmp/ch_ews_dry_run/gold")
os.environ.setdefault("MLFLOW_TRACKING_URI",   "sqlite:///mlflow.db")
os.environ.setdefault("PHI_HMAC_SALT",         "local-dev-salt-not-for-production")

from data_contracts.synthetic.generator import generate_cohort
from etl.silver.validate_and_clean import process_vitals_batch
from etl.gold.feature_assembly import compute_vital_aggregates
import pandas as pd

def run():
    logger.info("=== CH-EWS Local Dry Run ===")

    logger.info("Step 1: Generate synthetic cohort")
    cohort = generate_cohort(n_patients=50, vitals_per_patient=10)
    vitals_df = pd.DataFrame(cohort["vitals"])
    logger.info(f"  Generated {len(vitals_df)} vital events")

    logger.info("Step 2: Silver validation and de-identification")
    clean, quarantine = process_vitals_batch(vitals_df)
    logger.info(f"  Clean: {len(clean)} | Quarantine: {len(quarantine)}")

    logger.info("Step 3: Gold feature aggregation")
    import pandas as pd
    features = compute_vital_aggregates(clean, pd.Timestamp.now(tz="UTC"))
    logger.info(f"  Feature rows: {len(features)} | Columns: {len(features.columns)}")

    logger.info("=== Dry Run Complete ===")
    return 0

if __name__ == "__main__":
    sys.exit(run())
