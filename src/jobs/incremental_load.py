#!/usr/bin/env python3
"""Incremental Spark load with watermark tracking and audit logging.

This job simulates common production patterns:
- watermark-based incremental extraction
- idempotent merge/upsert behavior on business keys
- audit trail for success/failure and row counts
"""

from __future__ import annotations

import argparse
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql import types as T
from pyspark.sql.window import Window


TARGET_SCHEMA = T.StructType(
    [
        T.StructField("pipeline_name", T.StringType(), False),
        T.StructField("metric_date", T.DateType(), False),
        T.StructField("region", T.StringType(), False),
        T.StructField("channel", T.StringType(), False),
        T.StructField("entity", T.StringType(), False),
        T.StructField("event_type", T.StringType(), False),
        T.StructField("event_value", T.DoubleType(), False),
        T.StructField("event_ts", T.TimestampType(), False),
        T.StructField("batch_id", T.StringType(), False),
        T.StructField("ingested_at", T.TimestampType(), False),
    ]
)

WATERMARK_SCHEMA = T.StructType(
    [
        T.StructField("pipeline_name", T.StringType(), False),
        T.StructField("watermark_value", T.DateType(), False),
        T.StructField("updated_at", T.TimestampType(), False),
    ]
)

AUDIT_SCHEMA = T.StructType(
    [
        T.StructField("run_id", T.StringType(), False),
        T.StructField("pipeline_name", T.StringType(), False),
        T.StructField("status", T.StringType(), False),
        T.StructField("started_at", T.TimestampType(), False),
        T.StructField("finished_at", T.TimestampType(), False),
        T.StructField("window_start", T.DateType(), True),
        T.StructField("window_end", T.DateType(), True),
        T.StructField("rows_in_batch", T.IntegerType(), False),
        T.StructField("rows_in_target", T.IntegerType(), False),
        T.StructField("error_message", T.StringType(), True),
    ]
)


@dataclass
class JobArgs:
    pipeline_name: str
    jdbc_url: str
    jdbc_user: str
    jdbc_password: str
    target_table: str
    watermark_table: str
    audit_table: str
    run_date: date
    backfill_days: int
    simulate_failure: bool
    app_name: str


def parse_bool(raw: str) -> bool:
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}


def parse_args() -> JobArgs:
    parser = argparse.ArgumentParser(description="Run incremental Spark load with watermark + audit.")
    parser.add_argument("--pipeline-name", default="sample_incremental_pipeline")
    parser.add_argument("--target-jdbc-url", default="jdbc:postgresql://postgres:5432/pipeline")
    parser.add_argument("--target-user", default="pipeline")
    parser.add_argument("--target-password", default="pipeline")
    parser.add_argument("--target-table", default="analytics.fact_entity_events")
    parser.add_argument("--watermark-table", default="analytics.pipeline_watermarks")
    parser.add_argument("--audit-table", default="analytics.pipeline_runs")
    parser.add_argument("--run-date", default=date.today().isoformat(), help="Execution date (YYYY-MM-DD).")
    parser.add_argument("--backfill-days", type=int, default=1, help="Window size ending at run-date.")
    parser.add_argument("--simulate-failure", default="false", help="Set true to force a failure after extract.")
    parser.add_argument("--app-name", default="incremental-watermark-load")
    ns = parser.parse_args()

    return JobArgs(
        pipeline_name=ns.pipeline_name,
        jdbc_url=ns.target_jdbc_url,
        jdbc_user=ns.target_user,
        jdbc_password=ns.target_password,
        target_table=ns.target_table,
        watermark_table=ns.watermark_table,
        audit_table=ns.audit_table,
        run_date=date.fromisoformat(ns.run_date),
        backfill_days=max(1, ns.backfill_days),
        simulate_failure=parse_bool(ns.simulate_failure),
        app_name=ns.app_name,
    )


def jdbc_properties(args: JobArgs) -> dict[str, str]:
    return {
        "user": args.jdbc_user,
        "password": args.jdbc_password,
        "driver": "org.postgresql.Driver",
    }


def build_spark(app_name: str) -> SparkSession:
    return SparkSession.builder.appName(app_name).getOrCreate()


def read_table_or_empty(
    spark: SparkSession,
    url: str,
    table: str,
    props: dict[str, str],
    schema: T.StructType,
) -> DataFrame:
    try:
        return spark.read.jdbc(url=url, table=table, properties=props)
    except Exception:
        return spark.createDataFrame([], schema=schema)


def date_span(start: date, end: date) -> list[date]:
    days = (end - start).days
    return [start + timedelta(days=i) for i in range(days + 1)]


def build_incremental_batch(
    spark: SparkSession,
    args: JobArgs,
    window_start: date,
    window_end: date,
    batch_id: str,
    started_at: datetime,
) -> DataFrame:
    regions = ["north_america", "europe", "apac"]
    channels = ["web", "partner"]
    entities = ["orders", "customers", "products"]

    rows: list[tuple[str, date, str, str, str, str, float, datetime, str, datetime]] = []
    for metric_date in date_span(window_start, window_end):
        ordinal = metric_date.toordinal()
        for region_i, region in enumerate(regions, start=1):
            for channel_i, channel in enumerate(channels, start=1):
                for entity_i, entity in enumerate(entities, start=1):
                    val = float((ordinal % 97) + region_i * 8 + channel_i * 5 + entity_i * 11)
                    event_ts = datetime(
                        metric_date.year,
                        metric_date.month,
                        metric_date.day,
                        12,
                        (region_i * 10 + channel_i * 3 + entity_i) % 60,
                        tzinfo=timezone.utc,
                    )
                    rows.append(
                        (
                            args.pipeline_name,
                            metric_date,
                            region,
                            channel,
                            entity,
                            "upsert",
                            val,
                            event_ts,
                            batch_id,
                            started_at,
                        )
                    )

    return spark.createDataFrame(rows, schema=TARGET_SCHEMA)


def append_audit(
    spark: SparkSession,
    args: JobArgs,
    props: dict[str, str],
    *,
    run_id: str,
    status: str,
    started_at: datetime,
    finished_at: datetime,
    window_start: date | None,
    window_end: date | None,
    rows_in_batch: int,
    rows_in_target: int,
    error_message: str | None,
) -> None:
    audit_df = spark.createDataFrame(
        [
            (
                run_id,
                args.pipeline_name,
                status,
                started_at,
                finished_at,
                window_start,
                window_end,
                rows_in_batch,
                rows_in_target,
                error_message,
            )
        ],
        schema=AUDIT_SCHEMA,
    )
    audit_df.write.mode("append").jdbc(args.jdbc_url, args.audit_table, properties=props)


def main() -> None:
    args = parse_args()
    spark = build_spark(args.app_name)
    props = jdbc_properties(args)

    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc)

    try:
        watermark_df = read_table_or_empty(
            spark,
            args.jdbc_url,
            args.watermark_table,
            props,
            WATERMARK_SCHEMA,
        )
        target_df = read_table_or_empty(
            spark,
            args.jdbc_url,
            args.target_table,
            props,
            TARGET_SCHEMA,
        )

        max_watermark_row = (
            watermark_df.filter(F.col("pipeline_name") == F.lit(args.pipeline_name))
            .agg(F.max("watermark_value").alias("max_wm"))
            .collect()[0]
        )
        max_watermark = max_watermark_row["max_wm"]

        requested_start = args.run_date - timedelta(days=args.backfill_days - 1)
        if max_watermark is not None:
            window_start = max(requested_start, max_watermark + timedelta(days=1))
        else:
            window_start = requested_start
        window_end = args.run_date

        batch_id = f"{args.pipeline_name}-{args.run_date.isoformat()}"
        batch_df = spark.createDataFrame([], TARGET_SCHEMA)
        if window_start <= window_end:
            batch_df = build_incremental_batch(spark, args, window_start, window_end, batch_id, started_at)

        rows_in_batch = batch_df.count()
        if args.simulate_failure:
            raise RuntimeError("Simulated pipeline failure requested")

        merged_df = target_df.unionByName(batch_df, allowMissingColumns=True)
        dedupe_window = Window.partitionBy("metric_date", "region", "channel", "entity").orderBy(
            F.col("event_ts").desc(),
            F.col("ingested_at").desc(),
        )
        final_df = (
            merged_df.withColumn("rn", F.row_number().over(dedupe_window))
            .filter(F.col("rn") == F.lit(1))
            .drop("rn")
        )

        final_df.write.mode("overwrite").option("truncate", "true").jdbc(
            args.jdbc_url,
            args.target_table,
            properties=props,
        )
        rows_in_target = final_df.count()

        if window_start <= window_end:
            keep_others = watermark_df.filter(F.col("pipeline_name") != F.lit(args.pipeline_name))
            next_watermark = spark.createDataFrame(
                [(args.pipeline_name, window_end, datetime.now(timezone.utc))],
                WATERMARK_SCHEMA,
            )
            wm_out = keep_others.unionByName(next_watermark, allowMissingColumns=True)
            wm_out.write.mode("overwrite").option("truncate", "true").jdbc(
                args.jdbc_url,
                args.watermark_table,
                properties=props,
            )

        finished_at = datetime.now(timezone.utc)
        append_audit(
            spark,
            args,
            props,
            run_id=run_id,
            status="success",
            started_at=started_at,
            finished_at=finished_at,
            window_start=window_start if window_start <= window_end else None,
            window_end=window_end if window_start <= window_end else None,
            rows_in_batch=rows_in_batch,
            rows_in_target=rows_in_target,
            error_message=None,
        )

        print(
            "Incremental load succeeded "
            f"run_id={run_id} window={window_start}..{window_end} "
            f"rows_in_batch={rows_in_batch} rows_in_target={rows_in_target}"
        )
    except Exception as exc:
        finished_at = datetime.now(timezone.utc)
        append_audit(
            spark,
            args,
            props,
            run_id=run_id,
            status="failed",
            started_at=started_at,
            finished_at=finished_at,
            window_start=None,
            window_end=None,
            rows_in_batch=0,
            rows_in_target=0,
            error_message=str(exc)[:1000],
        )
        raise
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
