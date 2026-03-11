from __future__ import annotations

from datetime import datetime, timedelta

import boto3
import psycopg2
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.docker.operators.docker import DockerOperator


def ensure_lakehouse_bucket() -> None:
    s3 = boto3.client(
        "s3",
        endpoint_url="http://minio:9000",
        aws_access_key_id="minio",
        aws_secret_access_key="minio123",
        region_name="us-east-1",
    )
    bucket_name = "lakehouse"
    buckets = {bucket["Name"] for bucket in s3.list_buckets()["Buckets"]}
    if bucket_name not in buckets:
        s3.create_bucket(Bucket=bucket_name)


def ensure_pipeline_tables() -> None:
    ddl = """
    CREATE SCHEMA IF NOT EXISTS analytics;

    CREATE TABLE IF NOT EXISTS analytics.pipeline_watermarks (
      pipeline_name text PRIMARY KEY,
      watermark_value date NOT NULL,
      updated_at timestamptz NOT NULL DEFAULT NOW()
    );

    CREATE TABLE IF NOT EXISTS analytics.pipeline_runs (
      run_id uuid PRIMARY KEY,
      pipeline_name text NOT NULL,
      status text NOT NULL,
      started_at timestamptz NOT NULL,
      finished_at timestamptz NOT NULL,
      window_start date NULL,
      window_end date NULL,
      rows_in_batch integer NOT NULL DEFAULT 0,
      rows_in_target integer NOT NULL DEFAULT 0,
      error_message text NULL
    );

    CREATE TABLE IF NOT EXISTS analytics.fact_entity_events (
      pipeline_name text NOT NULL,
      metric_date date NOT NULL,
      region text NOT NULL,
      channel text NOT NULL,
      entity text NOT NULL,
      event_type text NOT NULL,
      event_value double precision NOT NULL,
      event_ts timestamptz NOT NULL,
      batch_id text NOT NULL,
      ingested_at timestamptz NOT NULL
    );
    """
    with psycopg2.connect(
        dbname="pipeline",
        user="pipeline",
        password="pipeline",
        host="postgres",
        port=5432,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(ddl)


def validate_incremental_results() -> None:
    checks = {
        "duplicate_business_keys": """
            SELECT COUNT(*)
            FROM (
              SELECT metric_date, region, channel, entity, COUNT(*)
              FROM analytics.fact_entity_events
              GROUP BY metric_date, region, channel, entity
              HAVING COUNT(*) > 1
            ) d
        """,
        "latest_pipeline_status": """
            SELECT status
            FROM analytics.pipeline_runs
            WHERE pipeline_name = 'sample_incremental_pipeline'
            ORDER BY started_at DESC
            LIMIT 1
        """,
    }

    with psycopg2.connect(
        dbname="pipeline",
        user="pipeline",
        password="pipeline",
        host="postgres",
        port=5432,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(checks["duplicate_business_keys"])
            dup_count = cur.fetchone()[0]
            if dup_count != 0:
                raise ValueError(f"Found duplicate business keys in fact table: {dup_count}")

            cur.execute(checks["latest_pipeline_status"])
            row = cur.fetchone()
            if row is None:
                raise ValueError("No pipeline_runs rows found for sample_incremental_pipeline")
            if row[0] != "success":
                raise ValueError(f"Latest incremental run is not successful: {row[0]}")


with DAG(
    dag_id="sample_spark_minio_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=True,
    max_active_runs=1,
    tags=["spark", "minio", "local-dev", "incremental", "watermark"],
    default_args={
        "owner": "data-platform",
        "retries": 2,
        "retry_delay": timedelta(minutes=2),
    },
) as dag:
    create_bucket = PythonOperator(
        task_id="create_lakehouse_bucket",
        python_callable=ensure_lakehouse_bucket,
    )

    init_pipeline_tables = PythonOperator(
        task_id="init_pipeline_tables",
        python_callable=ensure_pipeline_tables,
    )

    run_incremental = DockerOperator(
        task_id="run_incremental_load",
        image="bitnami/spark:3.5",
        command=(
            "bash -lc \""
            "spark-submit --master spark://spark:7077 "
            "--packages "
            "org.apache.hadoop:hadoop-aws:3.3.4,"
            "com.amazonaws:aws-java-sdk-bundle:1.12.262,"
            "org.postgresql:postgresql:42.7.4 "
            "/workspace/src/jobs/incremental_load.py "
            "--pipeline-name sample_incremental_pipeline "
            "--target-jdbc-url jdbc:postgresql://postgres:5432/pipeline "
            "--target-user pipeline "
            "--target-password pipeline "
            "--target-table analytics.fact_entity_events "
            "--watermark-table analytics.pipeline_watermarks "
            "--audit-table analytics.pipeline_runs "
            "--run-date {{ ds }} "
            "--backfill-days {{ dag_run.conf.get('backfill_days', 1) }} "
            "--simulate-failure {{ dag_run.conf.get('simulate_failure', false) }}"
            "\""
        ),
        docker_url="unix://var/run/docker.sock",
        network_mode="dab-cicd-pipeline_default",
        environment={
            "AWS_ACCESS_KEY_ID": "minio",
            "AWS_SECRET_ACCESS_KEY": "minio123",
            "MINIO_ENDPOINT": "http://minio:9000",
        },
        mount_tmp_dir=False,
        auto_remove=True,
    )

    validate_incremental = PythonOperator(
        task_id="validate_incremental",
        python_callable=validate_incremental_results,
    )

    [create_bucket, init_pipeline_tables] >> run_incremental >> validate_incremental
