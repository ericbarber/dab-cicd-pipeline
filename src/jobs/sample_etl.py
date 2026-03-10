#!/usr/bin/env python3
"""Minimal Spark ETL used for local CI and Airflow integration tests."""

from __future__ import annotations

import argparse
import os
from datetime import datetime, timezone

from pyspark.sql import SparkSession


def build_spark_session(app_name: str) -> SparkSession:
    spark = SparkSession.builder.appName(app_name).getOrCreate()

    # Configure MinIO when writing to s3a:// paths.
    endpoint = os.getenv("MINIO_ENDPOINT", "http://minio:9000")
    access_key = os.getenv("AWS_ACCESS_KEY_ID", "minio")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY", "minio123")
    hadoop_conf = spark.sparkContext._jsc.hadoopConfiguration()
    hadoop_conf.set("fs.s3a.endpoint", endpoint)
    hadoop_conf.set("fs.s3a.access.key", access_key)
    hadoop_conf.set("fs.s3a.secret.key", secret_key)
    hadoop_conf.set("fs.s3a.path.style.access", "true")
    hadoop_conf.set("fs.s3a.connection.ssl.enabled", "false")
    hadoop_conf.set("fs.s3a.aws.credentials.provider", "org.apache.hadoop.fs.s3a.SimpleAWSCredentialsProvider")

    return spark


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a sample ETL workload.")
    parser.add_argument(
        "--output",
        default="s3a://lakehouse/bronze/sample_etl",
        help="Output path (local path or s3a://bucket/key).",
    )
    parser.add_argument(
        "--app-name",
        default="sample-etl",
        help="Spark application name.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    spark = build_spark_session(args.app_name)

    now = datetime.now(timezone.utc).isoformat()
    rows = [
        ("orders", "created", now),
        ("customers", "updated", now),
        ("products", "created", now),
    ]
    df = spark.createDataFrame(rows, ["entity", "event_type", "event_ts"])
    df.write.mode("overwrite").parquet(args.output)

    print(f"Wrote {df.count()} records to {args.output}")
    spark.stop()


if __name__ == "__main__":
    main()
