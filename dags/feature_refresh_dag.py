"""
Airflow DAG — Feature Refresh
Rebuilds Gold aggregates and materializes features to Feast online store.
Schedule: every 5 minutes in production.
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator

DEFAULT_ARGS = {
    "owner": "ml-ops",
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
    "email_on_failure": True,
    "email": ["ml-ops@cedarhill.org"],
}

with DAG(
    dag_id="ch_ews_feature_refresh",
    default_args=DEFAULT_ARGS,
    schedule_interval="*/5 * * * *",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["ch-ews", "features", "gold"],
) as dag:

    def build_gold_aggregates(**ctx):
        import pandas as pd
        from etl.gold.feature_assembly import compute_vital_aggregates
        from config.loader import load_config
        cfg = load_config()
        as_of = pd.Timestamp(ctx["data_interval_end"], tz="UTC")
        # Load Silver vitals (last 48h) — replace with actual lake read
        vitals = pd.read_parquet(cfg["storage"]["silver_path"] + "/vitals/")
        agg_df = compute_vital_aggregates(vitals, as_of)
        out = cfg["storage"]["gold_path"] + f"/vitals_aggregated/{as_of.strftime('%Y%m%d_%H%M')}.parquet"
        agg_df.to_parquet(out, index=False)

    def materialize_feast(**ctx):
        from feast import FeatureStore
        import os
        store = FeatureStore(repo_path=".")
        store.materialize_incremental(end_date=ctx["data_interval_end"])

    build_gold = PythonOperator(
        task_id="build_gold_aggregates",
        python_callable=build_gold_aggregates,
    )

    materialize = PythonOperator(
        task_id="materialize_feast_online",
        python_callable=materialize_feast,
    )

    build_gold >> materialize
