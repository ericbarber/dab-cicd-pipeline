from __future__ import annotations

from datetime import datetime

import boto3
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


with DAG(
    dag_id="sample_spark_minio_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=False,
    tags=["spark", "minio", "local-dev"],
) as dag:
    create_bucket = PythonOperator(
        task_id="create_lakehouse_bucket",
        python_callable=ensure_lakehouse_bucket,
    )

    run_spark = DockerOperator(
        task_id="run_sample_etl",
        image="bitnami/spark:3.5",
        command=(
            "bash -lc \"cat > /tmp/minio_job.py <<'PY'\n"
            "from pyspark.sql import SparkSession\n"
            "spark = SparkSession.builder.appName('airflow-sample-etl').getOrCreate()\n"
            "rows = [('orders', 10), ('customers', 20), ('products', 30)]\n"
            "spark.createDataFrame(rows, ['entity', 'count']).write.mode('overwrite').parquet('s3a://lakehouse/bronze/sample_etl')\n"
            "spark.stop()\n"
            "PY\n"
            "spark-submit --master spark://spark:7077 "
            "--packages org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262 "
            "--conf spark.hadoop.fs.s3a.endpoint=http://minio:9000 "
            "--conf spark.hadoop.fs.s3a.access.key=minio "
            "--conf spark.hadoop.fs.s3a.secret.key=minio123 "
            "--conf spark.hadoop.fs.s3a.path.style.access=true "
            "--conf spark.hadoop.fs.s3a.connection.ssl.enabled=false "
            "--conf spark.hadoop.fs.s3a.aws.credentials.provider=org.apache.hadoop.fs.s3a.SimpleAWSCredentialsProvider "
            "/tmp/minio_job.py\""
        ),
        docker_url="unix://var/run/docker.sock",
        network_mode="dab-cicd-pipeline_default",
        environment={
            "MINIO_ENDPOINT": "http://minio:9000",
            "AWS_ACCESS_KEY_ID": "minio",
            "AWS_SECRET_ACCESS_KEY": "minio123",
        },
        mount_tmp_dir=False,
        auto_remove=True,
    )

    create_bucket >> run_spark
