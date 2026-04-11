"""
Airflow DAG — Batch Scoring (fallback / reconciliation)
Runs every 15 minutes to score all active encounters and reconcile with real-time scores.
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator

DEFAULT_ARGS = {
    "owner": "ml-ops",
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
    "email_on_failure": True,
    "email": ["ml-ops@cedarhill.org"],
}

with DAG(
    dag_id="ch_ews_batch_scoring",
    default_args=DEFAULT_ARGS,
    schedule_interval="*/15 * * * *",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["ch-ews", "scoring"],
) as dag:

    def run_batch_score(**ctx):
        import httpx, pandas as pd, os
        from feast import FeatureStore
        store = FeatureStore(repo_path=".")
        # Get all active encounters from Silver admissions
        # (stub — replace with actual admission query)
        active_encounters = pd.read_parquet(
            os.environ["DATA_LAKE_SILVER_PATH"] + "/admissions/active/"
        )[["encounter_id"]]
        inference_url = os.environ.get("INFERENCE_SERVICE_URL", "http://ews-inference:8000")

        for _, row in active_encounters.iterrows():
            try:
                features = store.get_online_features(
                    features=["vitals_features:*", "labs_features:*"],
                    entity_rows=[{"encounter_id": row["encounter_id"]}],
                ).to_dict()
                flat_features = {k: v[0] for k, v in features.items()
                                 if k != "encounter_id"}
                httpx.post(f"{inference_url}/predict", json={
                    "encounter_id": row["encounter_id"],
                    "features": flat_features,
                }, timeout=5)
            except Exception as exc:
                import logging
                logging.getLogger(__name__).warning(
                    "batch_score_failed", enc=row["encounter_id"], error=str(exc))

    PythonOperator(task_id="batch_score_active_encounters", python_callable=run_batch_score)
