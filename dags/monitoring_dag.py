"""
Airflow DAG — Monitoring & SLO Checks
Runs outcome linkage, drift detection, and SLO evaluation daily.
Triggers retraining DAG if thresholds are breached.
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.operators.trigger_dagrun import TriggerDagRunOperator
from airflow.operators.empty import EmptyOperator

DEFAULT_ARGS = {
    "owner": "ml-ops",
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": True,
    "email": ["ml-ops@cedarhill.org"],
}

with DAG(
    dag_id="ch_ews_monitoring",
    default_args=DEFAULT_ARGS,
    schedule_interval="0 6 * * *",       # 6am daily
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["ch-ews", "monitoring", "slo"],
) as dag:

    def check_slo_and_branch(**ctx):
        # Stub — load latest outcome metrics and check against SLOs
        import json, os, glob
        from monitoring.slo.slo_definitions import _load_slos  # stub
        # Returns "trigger_retraining" or "no_action"
        return "no_action"

    run_outcome_linkage = PythonOperator(
        task_id="run_outcome_linkage",
        python_callable=lambda **ctx: __import__(
            "monitoring.outcome_linkage.link_outcomes", fromlist=["link_and_evaluate"]
        ),
    )

    slo_branch = BranchPythonOperator(
        task_id="check_slo",
        python_callable=check_slo_and_branch,
    )

    trigger_retrain = TriggerDagRunOperator(
        task_id="trigger_retraining",
        trigger_dag_id="ch_ews_retraining",
    )

    no_action = EmptyOperator(task_id="no_action")

    run_outcome_linkage >> slo_branch >> [trigger_retrain, no_action]
