from __future__ import annotations

import subprocess
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator


def run_connector_ingest(**context) -> None:
    dag_run = context.get("dag_run")
    conf = dag_run.conf if dag_run else {}
    since_days = int(conf.get("since_days", 1))

    cmd = [
        "python",
        "/workspace/src/jobs/api_connector_ingest.py",
        "--since-days",
        str(max(1, since_days)),
        "--keycloak-url",
        "http://keycloak:8080",
        "--keycloak-realm",
        "local-pipeline",
        "--api-url",
        "http://mock-api:8000/v1/events",
        "--pg-host",
        "postgres",
        "--pg-port",
        "5432",
        "--pg-db",
        "pipeline",
        "--pg-user",
        "pipeline",
        "--pg-password",
        "pipeline",
    ]
    subprocess.run(cmd, check=True)


with DAG(
    dag_id="service_account_connector_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    tags=["connector", "oauth2", "service-account", "keycloak"],
    default_args={
        "owner": "data-platform",
        "retries": 1,
        "retry_delay": timedelta(minutes=1),
    },
) as dag:
    run_connector = PythonOperator(
        task_id="run_connector_ingest",
        python_callable=run_connector_ingest,
        provide_context=True,
    )

    run_connector
