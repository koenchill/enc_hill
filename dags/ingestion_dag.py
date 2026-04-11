"""
Airflow DAG — Ingestion Pipeline
Polls FHIR, validates against Bronze expectations, triggers Silver processing.
Schedule: every 10 minutes in production.
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator, ShortCircuitOperator
from airflow.operators.trigger_dagrun import TriggerDagRunOperator

DEFAULT_ARGS = {
    "owner": "ml-ops",
    "retries": 3,
    "retry_delay": timedelta(minutes=2),
    "email_on_failure": True,
    "email": ["ml-ops@cedarhill.org"],
}

with DAG(
    dag_id="ch_ews_ingestion",
    default_args=DEFAULT_ARGS,
    schedule_interval="*/10 * * * *",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["ch-ews", "ingestion", "bronze"],
) as dag:

    def poll_fhir(**ctx):
        from etl.connectors.fhir_client import FHIRConnector
        from datetime import timezone
        connector = FHIRConnector()
        since = ctx["data_interval_start"].replace(tzinfo=timezone.utc)
        count = connector.poll_since(since)
        return count > 0

    def validate_bronze(**ctx):
        from monitoring.data_quality.run_expectations import run_bronze_checks
        import os
        from datetime import timezone
        date_str = ctx["data_interval_start"].strftime("%Y/%m/%d")
        bronze = os.environ["DATA_LAKE_BRONZE_PATH"]
        passed = run_bronze_checks(
            vitals_path=f"{bronze}/vitals/{date_str}",
            labs_path=f"{bronze}/labs/{date_str}",
        )
        if not passed:
            raise ValueError("Bronze data quality check failed — batch quarantined")

    poll = ShortCircuitOperator(
        task_id="poll_fhir",
        python_callable=poll_fhir,
    )

    validate = PythonOperator(
        task_id="validate_bronze",
        python_callable=validate_bronze,
    )

    trigger_silver = TriggerDagRunOperator(
        task_id="trigger_silver_processing",
        trigger_dag_id="ch_ews_silver_processing",
    )

    poll >> validate >> trigger_silver
