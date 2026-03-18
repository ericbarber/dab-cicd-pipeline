#!/usr/bin/env python3
"""Ingest Bigeye Snowflake share objects into local Postgres for reporting."""

from __future__ import annotations

import argparse
import os
import uuid
from datetime import datetime, timezone
from typing import Any

import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_values
import snowflake.connector


CORE_OBJECTS = [
    "DIM_METRIC",
    "FACT_METRIC_RUN",
    "DIM_ISSUE",
    "DIM_COLLECTION",
    "FACT_COLLECTION_METRIC",
    "DIM_DELTA",
    "FACT_DELTA_RUN",
    "AGG_WORKSPACE_MONTHLY",
]

OPTIONAL_OBJECTS = [
    "DIM_LINKED_COLUMNS",
    "DIM_TEMPLATE",
    "FACT_COLUMN_PROFILE",
    "FACT_METRIC_REVISION_HISTORY",
    "FACT_TABLE_PROFILE",
    "FACT_WORKSPACE_ACCESS",
]

PREFERRED_COLUMNS: dict[str, list[str]] = {
    "DIM_METRIC": [
        "WORKSPACE_ID",
        "WORKSPACE_NAME",
        "SOURCE_ID",
        "SOURCE_NAME",
        "SCHEMA_ID",
        "SCHEMA_NAME",
        "DATASET_ID",
        "DATASET_NAME",
        "METRIC_ID",
        "RCT_COLUMN",
        "METRIC_NAME",
        "METRIC_GIVEN_NAME",
        "METRIC_TEMPLATE_ID",
        "METRIC_CATEGORY",
        "NEW_METRIC_CATEGORY",
        "METRIC_TYPE",
        "METRIC_CREATED_BY_ID",
        "METRIC_CREATED_AT",
        "METRIC_UPDATED_AT",
        "METRIC_DELETED_AT",
        "THRESHOLD_TYPE",
        "THRESHOLD_BOUND",
        "THRESHOLD_SENSITIVITY",
        "METRIC_IS_DEPLOYED",
        "IS_MUTED",
        "_LOADED_AT_TS",
    ],
    "FACT_METRIC_RUN": [
        "WORKSPACE_ID",
        "WORKSPACE_NAME",
        "METRIC_ID",
        "METRIC_RUN_ID",
        "ISSUE_ID",
        "METRIC_RUN_STATUS",
        "METRIC_RUN_FAILURE_REASON",
        "METRIC_FAILED_MESSAGE",
        "METRIC_RUN_AT",
        "ROWS_SCANNED",
        "ROWS_MATCHED",
        "_LOADED_AT_TS",
    ],
    "DIM_ISSUE": [
        "WORKSPACE_ID",
        "METRIC_ID",
        "ISSUE_ID",
        "ISSUE_CREATED_AT",
        "ISSUE_ACKED_AT",
        "ISSUE_CURRENT_STATUS",
        "ISSUE_PRIORITY_SCORE",
        "IS_INCIDENT",
        "IS_ROOT_CAUSE",
        "NUM_IMPACTED_OBJECTS",
        "ISSUE_CLOSED_AT",
        "FIRST_ACTIVITY_AT",
        "LAST_ACTIVITY_AT",
        "_LOADED_AT_TS",
    ],
    "DIM_COLLECTION": [
        "WORKSPACE_ID",
        "COLLECTION_ID",
        "COLLECTION_NAME",
        "_LOADED_AT_TS",
    ],
    "FACT_COLLECTION_METRIC": [
        "WORKSPACE_ID",
        "COLLECTION_ID",
        "METRIC_ID",
        "_LOADED_AT_TS",
    ],
    "DIM_DELTA": [
        "DELTA_ID",
        "DELTA_NAME",
        "LAST_RUN_AT",
        "_LOADED_AT_TS",
    ],
    "FACT_DELTA_RUN": [
        "DELTA_METRIC_RUN_ID",
        "DELTA_ID",
        "DELTA_NAME",
        "DELTA_METRIC_RUN_AT",
        "TOTAL_METRIC_COUNT",
        "FAILED_METRIC_COUNT",
        "_LOADED_AT_TS",
    ],
    "AGG_WORKSPACE_MONTHLY": [
        "WORKSPACE_ID",
        "WORKSPACE_NAME",
        "METRIC_RUN_MONTH",
        "CNT_METRIC_RUNS",
        "CNTD_METRICS",
        "CNTD_DATASETS",
        "CNTD_BILLABLE_METRIC_RUNS",
        "CNT_BILLABLE_METRIC_RUNS",
        "CNTD_BILLABLE_DATASETS",
        "CNT_BILLABLE_DATASETS",
        "_LOADED_AT_TS",
    ],
}

TYPE_MAP = {
    "NUMBER": "numeric",
    "DECIMAL": "numeric",
    "NUMERIC": "numeric",
    "FLOAT": "double precision",
    "DOUBLE": "double precision",
    "BOOLEAN": "boolean",
    "DATE": "date",
    "TIMESTAMP_NTZ": "timestamp",
    "TIMESTAMP_LTZ": "timestamptz",
    "TIMESTAMP_TZ": "timestamptz",
    "TIME": "time",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest Bigeye share tables from Snowflake to Postgres.")
    parser.add_argument("--source-database", default=os.getenv("BIGEYE_SNOWFLAKE_DATABASE", ""))
    parser.add_argument("--source-schema", default=os.getenv("BIGEYE_SNOWFLAKE_SCHEMA", ""))
    parser.add_argument("--target-schema", default="bigeye")
    parser.add_argument("--pipeline-name", default="bigeye_share_ingest")
    parser.add_argument("--batch-size", type=int, default=2000)
    parser.add_argument(
        "--reporting-only",
        action="store_true",
        help="Skip Snowflake ingest and rebuild reporting views from the local Postgres bigeye schema only.",
    )
    return parser.parse_args()


def require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def normalize_snowflake_host(raw: str) -> str:
    host = raw.strip()
    if host.startswith("https://"):
        host = host[len("https://") :]
    if host.startswith("http://"):
        host = host[len("http://") :]
    return host.rstrip("/")


def derive_account_from_host(host: str) -> str:
    normalized = normalize_snowflake_host(host)
    marker = ".snowflakecomputing.com"
    if normalized.endswith(marker):
        return normalized[: -len(marker)]
    return normalized.split(".", 1)[0]


def sf_connect() -> snowflake.connector.SnowflakeConnection:
    user = require_env("SNOWFLAKE_USER")
    password = require_env("SNOWFLAKE_PASSWORD")
    role = os.getenv("SNOWFLAKE_ROLE")
    warehouse = os.getenv("SNOWFLAKE_WAREHOUSE")
    database = os.getenv("BIGEYE_SNOWFLAKE_DATABASE", "").strip() or None

    account = os.getenv("SNOWFLAKE_ACCOUNT", "").strip()
    host = os.getenv("SNOWFLAKE_HOST", "").strip()
    if not account and host:
        account = derive_account_from_host(host)

    # Backward-compatible fallback when host is not provided.
    return snowflake.connector.connect(
        account=account or require_env("SNOWFLAKE_ACCOUNT"),
        user=user,
        password=password,
        role=role,
        warehouse=warehouse,
        database=database,
    )


def pg_connect() -> psycopg2.extensions.connection:
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname=os.getenv("POSTGRES_DB", "pipeline"),
        user=os.getenv("POSTGRES_USER", "pipeline"),
        password=os.getenv("POSTGRES_PASSWORD", "pipeline"),
    )


def pg_type(sf_type: str) -> str:
    base = sf_type.split("(", 1)[0].upper()
    return TYPE_MAP.get(base, "text")


def fetch_columns(sf_cur: Any, database: str, schema: str, table: str) -> list[tuple[str, str]]:
    quoted_db = '"' + database.replace('"', '""') + '"'
    query = f"""
        SELECT column_name, data_type
        FROM {quoted_db}.information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position
    """
    sf_cur.execute(query, (schema, table))
    return [(row[0].lower(), row[1]) for row in sf_cur.fetchall()]


def select_columns_for_table(table: str, columns: list[tuple[str, str]]) -> list[tuple[str, str]]:
    preferred = PREFERRED_COLUMNS.get(table)
    if not preferred:
        return columns
    preferred_lower = {c.lower() for c in preferred}
    selected = [(name, sf_type) for name, sf_type in columns if name in preferred_lower]
    # If preferred projection becomes empty (unexpected schema drift), keep full fallback.
    return selected or columns


def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def discover_objects(sf_cur: Any, database: str, schema: str) -> set[str]:
    quoted_db = '"' + database.replace('"', '""') + '"'
    query = f"""
        SELECT table_name
        FROM {quoted_db}.information_schema.tables
        WHERE table_schema = %s
          AND table_type IN ('BASE TABLE', 'VIEW', 'MATERIALIZED VIEW')
    """
    sf_cur.execute(query, (schema,))
    return {row[0] for row in sf_cur.fetchall()}


def resolve_existing_column(pg_cur: Any, schema: str, table: str, candidates: list[str]) -> str:
    existing = fetch_existing_columns(pg_cur, schema, table)
    for candidate in candidates:
        if candidate in existing:
            return candidate
    raise ValueError(
        f"None of the expected columns found for {schema}.{table}: {', '.join(candidates)}"
    )


def fetch_existing_columns(pg_cur: Any, schema: str, table: str) -> set[str]:
    pg_cur.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        """,
        (schema, table),
    )
    return {row[0] for row in pg_cur.fetchall()}


def table_exists(pg_cur: Any, schema: str, table: str) -> bool:
    pg_cur.execute(
        """
        SELECT EXISTS (
          SELECT 1
          FROM information_schema.tables
          WHERE table_schema = %s
            AND table_name = %s
        )
        """,
        (schema, table),
    )
    return bool(pg_cur.fetchone()[0])


def ensure_target_table(pg_cur: Any, schema: str, table: str, columns: list[tuple[str, str]]) -> None:
    pg_cur.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {};").format(sql.Identifier(schema)))

    col_defs: list[sql.SQL] = []
    for col_name, sf_type in columns:
        col_defs.append(sql.SQL("{} {} NULL").format(sql.Identifier(col_name), sql.SQL(pg_type(sf_type))))

    table_name = table.lower()
    if not table_exists(pg_cur, schema, table_name):
        ddl = sql.SQL("CREATE TABLE IF NOT EXISTS {}.{} ({})").format(
            sql.Identifier(schema),
            sql.Identifier(table_name),
            sql.SQL(", ").join(col_defs),
        )
        pg_cur.execute(ddl)
    else:
        existing_columns = fetch_existing_columns(pg_cur, schema, table_name)
        missing_columns = [
            (col_name, sf_type) for col_name, sf_type in columns if col_name not in existing_columns
        ]
        for col_name, sf_type in missing_columns:
            pg_cur.execute(
                sql.SQL("ALTER TABLE {}.{} ADD COLUMN IF NOT EXISTS {} {} NULL").format(
                    sql.Identifier(schema),
                    sql.Identifier(table_name),
                    sql.Identifier(col_name),
                    sql.SQL(pg_type(sf_type)),
                )
            )

    pg_cur.execute(
        sql.SQL("DELETE FROM {}.{};").format(sql.Identifier(schema), sql.Identifier(table_name))
    )


def is_secure_object_error(exc: Exception) -> bool:
    return "Error in secure object" in str(exc)


def discover_loadable_columns(
    sf_cur: Any, database: str, schema: str, table: str, columns: list[tuple[str, str]]
) -> tuple[list[tuple[str, str]], list[str]]:
    from_ref = f"{quote_ident(database)}.{quote_ident(schema)}.{quote_ident(table)}"
    safe: list[tuple[str, str]] = []
    skipped: list[str] = []

    for name, sf_type in columns:
        # Some secure views fail only for certain column combinations. Build a working
        # projection incrementally and test the exact projected SELECT shape.
        candidate = safe + [(name, sf_type)]
        projected = ", ".join([quote_ident(col_name.upper()) for col_name, _ in candidate])
        test_query = f"SELECT {projected} FROM {from_ref} LIMIT 1"
        try:
            sf_cur.execute(test_query)
            sf_cur.fetchall()
            safe = candidate
        except snowflake.connector.errors.ProgrammingError as exc:
            if is_secure_object_error(exc):
                skipped.append(name)
                continue
            raise

    return safe, skipped


def copy_table_with_columns(
    sf_cur: Any,
    pg_cur: Any,
    database: str,
    schema: str,
    table: str,
    columns: list[tuple[str, str]],
    batch_size: int,
) -> int:
    ensure_target_table(pg_cur, "bigeye", table, columns)

    quoted_cols = ", ".join([quote_ident(name.upper()) for name, _ in columns])
    sf_query = f'SELECT {quoted_cols} FROM {quote_ident(database)}.{quote_ident(schema)}.{quote_ident(table)}'
    sf_cur.execute(sf_query)

    inserted = 0
    col_names = [c for c, _ in columns]
    insert_stmt = sql.SQL("INSERT INTO {}.{} ({}) VALUES %s").format(
        sql.Identifier("bigeye"),
        sql.Identifier(table.lower()),
        sql.SQL(", ").join(sql.Identifier(c) for c in col_names),
    )

    while True:
        rows = sf_cur.fetchmany(batch_size)
        if not rows:
            break
        execute_values(pg_cur, insert_stmt.as_string(pg_cur), rows, page_size=batch_size)
        inserted += len(rows)

    return inserted


def copy_table(
    sf_cur: Any,
    pg_cur: Any,
    database: str,
    schema: str,
    table: str,
    batch_size: int,
) -> int:
    available_columns = fetch_columns(sf_cur, database, schema, table)
    if not available_columns:
        raise ValueError(f"No columns found for {database}.{schema}.{table}")
    columns = select_columns_for_table(table, available_columns)

    try:
        return copy_table_with_columns(sf_cur, pg_cur, database, schema, table, columns, batch_size)
    except snowflake.connector.errors.ProgrammingError as exc:
        if not is_secure_object_error(exc):
            raise

        print(f"warning table={table} encountered secure-view error; probing loadable columns")
        safe_columns, skipped_columns = discover_loadable_columns(sf_cur, database, schema, table, columns)
        if not safe_columns:
            raise ValueError(f"No loadable columns found for {database}.{schema}.{table}") from exc

        if skipped_columns:
            print(f"warning table={table} skipping columns due to secure-view errors: {', '.join(skipped_columns)}")
        else:
            print(f"warning table={table} retrying with projection fallback")
        return copy_table_with_columns(sf_cur, pg_cur, database, schema, table, safe_columns, batch_size)


def write_audit(
    pg_cur: Any,
    *,
    run_id: str,
    pipeline_name: str,
    status: str,
    started_at: datetime,
    finished_at: datetime,
    rows_in_batch: int,
    rows_in_target: int,
    error_message: str | None,
) -> None:
    pg_cur.execute(
        """
        CREATE SCHEMA IF NOT EXISTS analytics;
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
        """
    )
    pg_cur.execute(
        """
        INSERT INTO analytics.pipeline_runs (
          run_id, pipeline_name, status, started_at, finished_at,
          window_start, window_end, rows_in_batch, rows_in_target, error_message
        ) VALUES (%s, %s, %s, %s, %s, NULL, NULL, %s, %s, %s)
        """,
        (
            run_id,
            pipeline_name,
            status,
            started_at,
            finished_at,
            rows_in_batch,
            rows_in_target,
            error_message,
        ),
    )


def create_reporting_views(pg_cur: Any) -> None:
    billable_metric_runs_col = resolve_existing_column(
        pg_cur,
        "bigeye",
        "agg_workspace_monthly",
        ["cntd_billable_metric_runs", "cnt_billable_metric_runs"],
    )
    billable_datasets_col = resolve_existing_column(
        pg_cur,
        "bigeye",
        "agg_workspace_monthly",
        ["cntd_billable_datasets", "cnt_billable_datasets"],
    )
    issue_columns = fetch_existing_columns(pg_cur, "bigeye", "dim_issue")
    issue_acked_at_expr = (
        "issue_acked_at::timestamptz" if "issue_acked_at" in issue_columns else "NULL::timestamptz"
    )
    issue_incident_expr = "COALESCE(is_incident, false)" if "is_incident" in issue_columns else "false"
    issue_root_cause_expr = (
        "COALESCE(is_root_cause, false)" if "is_root_cause" in issue_columns else "false"
    )
    issue_impacted_expr = (
        "COALESCE(num_impacted_objects, 0)::int"
        if "num_impacted_objects" in issue_columns
        else "0::int"
    )
    issue_priority_expr = (
        """
        CASE
          WHEN NULLIF(TRIM(COALESCE(i.issue_priority_score::text, '')), '') ~ '^[0-9]+(\\.[0-9]+)?$'
          THEN i.issue_priority_score::numeric
          ELSE 1::numeric
        END
        """
        if "issue_priority_score" in issue_columns
        else "1::numeric"
    )
    dim_metric_columns = fetch_existing_columns(pg_cur, "bigeye", "dim_metric")
    metric_template_present_expr = (
        "CASE WHEN NULLIF(TRIM(COALESCE(m.metric_template_id::text, '')), '') IS NOT NULL THEN 1 ELSE 0 END"
        if "metric_template_id" in dim_metric_columns
        else "0"
    )
    linked_columns_exists = table_exists(pg_cur, "bigeye", "dim_linked_columns")
    column_profile_exists = table_exists(pg_cur, "bigeye", "fact_column_profile")
    revision_history_exists = table_exists(pg_cur, "bigeye", "fact_metric_revision_history")
    revision_columns = (
        fetch_existing_columns(pg_cur, "bigeye", "fact_metric_revision_history")
        if revision_history_exists
        else set()
    )
    if "revision_timestamp" in revision_columns:
        revision_timestamp_expr = "r.revision_timestamp::timestamptz"
    elif "updated_at" in revision_columns:
        revision_timestamp_expr = "r.updated_at::timestamptz"
    elif "created_at" in revision_columns:
        revision_timestamp_expr = "r.created_at::timestamptz"
    else:
        revision_timestamp_expr = "NULL::timestamptz"
    if "rev_id" in revision_columns:
        revision_id_expr = "r.rev_id::text"
    elif "revision_id" in revision_columns:
        revision_id_expr = "r.revision_id::text"
    else:
        revision_id_expr = "md5(COALESCE(r.metric_id::text, '') || COALESCE(" + revision_timestamp_expr + "::text, ''))"
    if revision_history_exists:
        revision_events_cte = f"""
        revision_events AS (
          SELECT
            COALESCE(m.workspace_name, m.workspace_id, r.workspace_name, r.workspace_id) AS workspace,
            COUNT(DISTINCT {revision_id_expr})::int AS revision_events_30d
          FROM bigeye.fact_metric_revision_history r
          LEFT JOIN bigeye.dim_metric m ON m.metric_id = r.metric_id
          WHERE COALESCE({revision_timestamp_expr}, NOW()) >= NOW() - INTERVAL '30 days'
          GROUP BY 1
        ),
        """
    else:
        revision_events_cte = """
        revision_events AS (
          SELECT
            COALESCE(workspace_name, workspace_id) AS workspace,
            0::int AS revision_events_30d
          FROM bigeye.dim_metric
          GROUP BY 1
        ),
        """
    if linked_columns_exists:
        linked_columns_coverage_cte = """
        linked_metrics AS (
          SELECT
            COALESCE(m.workspace_name, m.workspace_id) AS workspace,
            COUNT(DISTINCT m.metric_id)::int AS total_metrics,
            COUNT(DISTINCT CASE WHEN lc.metric_id IS NOT NULL THEN m.metric_id END)::int AS linked_metrics
          FROM bigeye.dim_metric m
          LEFT JOIN bigeye.dim_linked_columns lc
            ON lc.metric_id = m.metric_id
           AND lc.deleted_at IS NULL
          WHERE m.metric_deleted_at IS NULL
          GROUP BY 1
        )
        """
    else:
        linked_columns_coverage_cte = """
        linked_metrics AS (
          SELECT
            COALESCE(workspace_name, workspace_id) AS workspace,
            COUNT(DISTINCT metric_id)::int AS total_metrics,
            0::int AS linked_metrics
          FROM bigeye.dim_metric
          WHERE metric_deleted_at IS NULL
          GROUP BY 1
        )
        """
    if column_profile_exists:
        profiled_unmonitored_cte = """
        profiled_fields AS (
          SELECT
            COALESCE(workspace_name, workspace_id) AS workspace,
            dataset_id,
            COALESCE(dataset_name, dataset_id) AS dataset,
            LOWER(COALESCE(dataset_field_name, '')) AS dataset_field_name
          FROM bigeye.fact_column_profile
          WHERE COALESCE(dataset_field_name, '') <> ''
        ),
        monitor_fields AS (
          SELECT
            COALESCE(workspace_name, workspace_id) AS workspace,
            dataset_id,
            LOWER(COALESCE(column_name, rct_column, '')) AS monitored_field_name
          FROM bigeye.dim_metric
          WHERE metric_deleted_at IS NULL
            AND COALESCE(column_name, rct_column, '') <> ''
        )
        """
    else:
        profiled_unmonitored_cte = """
        profiled_fields AS (
          SELECT
            COALESCE(workspace_name, workspace_id) AS workspace,
            dataset_id,
            COALESCE(dataset_name, dataset_id) AS dataset,
            NULL::text AS dataset_field_name
          FROM bigeye.dim_metric
          WHERE false
        ),
        monitor_fields AS (
          SELECT
            COALESCE(workspace_name, workspace_id) AS workspace,
            dataset_id,
            NULL::text AS monitored_field_name
          FROM bigeye.dim_metric
          WHERE false
        )
        """

    # This view intentionally changed shape (fewer columns) to simplify RCT reporting.
    # Postgres cannot drop view columns via CREATE OR REPLACE, so recreate it explicitly.
    pg_cur.execute("DROP VIEW IF EXISTS analytics.bigeye_governance_rct_column_profile;")

    pg_cur.execute(
        f"""
        CREATE SCHEMA IF NOT EXISTS analytics;

        CREATE OR REPLACE VIEW analytics.bigeye_engineering_daily_status AS
        SELECT
          date_trunc('day', COALESCE(metric_run_at::timestamptz, NOW()))::date AS run_day,
          LOWER(COALESCE(metric_run_status, 'unknown')) AS run_status,
          COUNT(*)::int AS runs
        FROM bigeye.fact_metric_run
        WHERE COALESCE(metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '14 days'
        GROUP BY 1, 2;

        CREATE OR REPLACE VIEW analytics.bigeye_engineering_pass_rate_trend_30d AS
        WITH d AS (
          SELECT
            date_trunc('day', COALESCE(metric_run_at::timestamptz, NOW()))::date AS run_day,
            COUNT(*)::int AS total_runs,
            SUM(CASE WHEN LOWER(COALESCE(metric_run_status, '')) IN ('failed', 'error') THEN 1 ELSE 0 END)::int AS failed_runs,
            SUM(CASE WHEN LOWER(COALESCE(metric_run_status, '')) IN ('passed', 'success') THEN 1 ELSE 0 END)::int AS passed_runs
          FROM bigeye.fact_metric_run
          WHERE COALESCE(metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
          GROUP BY 1
        )
        SELECT
          run_day,
          total_runs,
          failed_runs,
          passed_runs,
          ROUND((passed_runs::numeric / NULLIF(total_runs, 0)) * 100, 2) AS pass_rate_pct
        FROM d;

        CREATE OR REPLACE VIEW analytics.bigeye_engineering_failure_reason_trend_30d AS
        WITH base AS (
          SELECT
            date_trunc('day', COALESCE(metric_run_at::timestamptz, NOW()))::date AS run_day,
            COALESCE(NULLIF(TRIM(metric_run_failure_reason), ''), 'unknown') AS metric_run_failure_reason
          FROM bigeye.fact_metric_run
          WHERE COALESCE(metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
            AND LOWER(COALESCE(metric_run_status, '')) IN ('failed', 'error')
        ),
        top_reasons AS (
          SELECT metric_run_failure_reason
          FROM base
          GROUP BY metric_run_failure_reason
          ORDER BY COUNT(*) DESC
          LIMIT 12
        )
        SELECT
          run_day,
          CASE
            WHEN metric_run_failure_reason IN (SELECT metric_run_failure_reason FROM top_reasons)
            THEN metric_run_failure_reason
            ELSE 'other'
          END AS metric_run_failure_reason,
          COUNT(*)::int AS failed_runs
        FROM base
        GROUP BY 1, 2;

        CREATE OR REPLACE VIEW analytics.bigeye_engineering_run_volume_minute_24h AS
        SELECT
          date_trunc('minute', COALESCE(metric_run_at::timestamptz, NOW())) AS run_minute,
          COUNT(*)::int AS metric_runs
        FROM bigeye.fact_metric_run
        WHERE COALESCE(metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '24 hours'
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_engineering_dataset_failure AS
        WITH r AS (
          SELECT
            COALESCE(m.workspace_name, m.workspace_id) AS workspace,
            COALESCE(m.dataset_name, m.dataset_id) AS dataset,
            COUNT(*)::int AS total_runs,
            SUM(CASE WHEN LOWER(COALESCE(f.metric_run_status, '')) IN ('failed', 'error') THEN 1 ELSE 0 END)::int AS failed_runs
          FROM bigeye.fact_metric_run f
          LEFT JOIN bigeye.dim_metric m ON m.metric_id = f.metric_id
          WHERE COALESCE(f.metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
          GROUP BY 1, 2
        )
        SELECT
          workspace,
          dataset,
          total_runs,
          failed_runs,
          ROUND((failed_runs::numeric / NULLIF(total_runs, 0)) * 100, 2) AS failure_rate_pct
        FROM r
        WHERE total_runs >= 20;

        CREATE OR REPLACE VIEW analytics.bigeye_engineering_open_issues AS
        SELECT
          COALESCE(issue_current_status, 'unknown') AS issue_status,
          COUNT(*)::int AS issues,
          AVG(
            CASE
              WHEN NULLIF(TRIM(COALESCE(issue_priority_score::text, '')), '') ~ '^[0-9]+$'
              THEN issue_priority_score::numeric
              ELSE NULL
            END
          ) AS avg_priority
        FROM bigeye.dim_issue
        WHERE LOWER(COALESCE(issue_current_status, '')) NOT IN ('closed', 'resolved')
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_management_workspace_coverage AS
        WITH latest_month AS (
          SELECT MAX(metric_run_month) AS metric_run_month
          FROM bigeye.agg_workspace_monthly
        )
        SELECT
          a.workspace_id,
          a.workspace_name,
          a.metric_run_month,
          a.cnt_metric_runs,
          a.cntd_metrics,
          a.cntd_datasets,
          a.{billable_metric_runs_col} AS cntd_billable_metric_runs,
          a.{billable_datasets_col} AS cntd_billable_datasets,
          ROUND((a.{billable_datasets_col}::numeric / NULLIF(a.cntd_datasets, 0)) * 100, 2) AS billable_dataset_coverage_pct,
          ROUND((a.{billable_metric_runs_col}::numeric / NULLIF(a.cnt_metric_runs, 0)) * 100, 2) AS billable_run_coverage_pct
        FROM bigeye.agg_workspace_monthly a
        JOIN latest_month lm ON lm.metric_run_month = a.metric_run_month;

        CREATE OR REPLACE VIEW analytics.bigeye_management_coverage_trend AS
        SELECT
          metric_run_month,
          SUM(cnt_metric_runs)::int AS cnt_metric_runs,
          SUM(cntd_metrics)::int AS cntd_metrics,
          SUM(cntd_datasets)::int AS cntd_datasets,
          SUM({billable_metric_runs_col})::int AS cntd_billable_metric_runs,
          SUM({billable_datasets_col})::int AS cntd_billable_datasets
        FROM bigeye.agg_workspace_monthly
        GROUP BY metric_run_month;

        CREATE OR REPLACE VIEW analytics.bigeye_management_coverage_trend_monthly AS
        SELECT
          to_date(LEFT(metric_run_month::text, 7) || '-01', 'YYYY-MM-DD') AS metric_run_month_date,
          SUM(cnt_metric_runs)::int AS cnt_metric_runs,
          SUM({billable_metric_runs_col})::int AS cntd_billable_metric_runs,
          SUM(cntd_datasets)::int AS cntd_datasets,
          SUM({billable_datasets_col})::int AS cntd_billable_datasets,
          ROUND(
            (SUM({billable_metric_runs_col})::numeric / NULLIF(SUM(cnt_metric_runs)::numeric, 0)) * 100,
            2
          ) AS billable_run_coverage_pct,
          ROUND(
            (SUM({billable_datasets_col})::numeric / NULLIF(SUM(cntd_datasets)::numeric, 0)) * 100,
            2
          ) AS billable_dataset_coverage_pct
        FROM bigeye.agg_workspace_monthly
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_management_billable_dataset_rank AS
        WITH latest_month AS (
          SELECT MAX(LEFT(metric_run_month::text, 7)) AS metric_run_month
          FROM bigeye.agg_workspace_monthly
        ),
        dataset_runs AS (
          SELECT
            COALESCE(m.workspace_name, m.workspace_id) AS workspace,
            COALESCE(m.dataset_name, m.dataset_id) AS dataset,
            COUNT(*)::int AS metric_runs,
            SUM(COALESCE(f.rows_scanned, 0))::bigint AS rows_scanned,
            SUM(COALESCE(f.rows_matched, 0))::bigint AS rows_matched,
            to_char(date_trunc('month', COALESCE(f.metric_run_at::timestamptz, NOW())), 'YYYY-MM') AS run_month
          FROM bigeye.fact_metric_run f
          LEFT JOIN bigeye.dim_metric m ON m.metric_id = f.metric_id
          GROUP BY 1, 2, 6
        )
        SELECT
          workspace,
          dataset,
          run_month AS metric_run_month,
          metric_runs,
          rows_scanned,
          rows_matched
        FROM dataset_runs
        WHERE run_month = (SELECT metric_run_month FROM latest_month);

        CREATE OR REPLACE VIEW analytics.bigeye_engineering_workspace_reliability_30d AS
        WITH r AS (
          SELECT
            COALESCE(m.workspace_name, m.workspace_id) AS workspace,
            COUNT(*)::int AS total_runs,
            SUM(CASE WHEN LOWER(COALESCE(f.metric_run_status, '')) IN ('failed', 'error') THEN 1 ELSE 0 END)::int AS failed_runs,
            SUM(CASE WHEN LOWER(COALESCE(f.metric_run_status, '')) IN ('passed', 'success') THEN 1 ELSE 0 END)::int AS passed_runs,
            percentile_cont(0.95) WITHIN GROUP (ORDER BY COALESCE(f.rows_scanned, 0)::numeric) AS p95_rows_scanned
          FROM bigeye.fact_metric_run f
          LEFT JOIN bigeye.dim_metric m ON m.metric_id = f.metric_id
          WHERE COALESCE(f.metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
          GROUP BY 1
        )
        SELECT
          workspace,
          total_runs,
          failed_runs,
          passed_runs,
          ROUND((passed_runs::numeric / NULLIF(total_runs, 0)) * 100, 2) AS pass_rate_pct,
          ROUND((failed_runs::numeric / NULLIF(total_runs, 0)) * 100, 2) AS failure_rate_pct,
          COALESCE(p95_rows_scanned, 0)::bigint AS p95_rows_scanned
        FROM r;

        CREATE OR REPLACE VIEW analytics.bigeye_engineering_metric_staleness AS
        WITH last_run AS (
          SELECT
            metric_id,
            MAX(metric_run_at::timestamptz) AS last_run_at
          FROM bigeye.fact_metric_run
          GROUP BY metric_id
        )
        SELECT
          COALESCE(m.workspace_name, m.workspace_id) AS workspace,
          COALESCE(m.dataset_name, m.dataset_id) AS dataset,
          m.metric_id,
          COALESCE(m.metric_name, m.metric_given_name, m.metric_id) AS metric_name,
          lr.last_run_at,
          CASE
            WHEN lr.last_run_at IS NULL THEN 'never_run'
            WHEN lr.last_run_at < NOW() - INTERVAL '30 days' THEN 'stale_30d_plus'
            WHEN lr.last_run_at < NOW() - INTERVAL '7 days' THEN 'stale_7d_30d'
            ELSE 'active_7d'
          END AS staleness_bucket
        FROM bigeye.dim_metric m
        LEFT JOIN last_run lr ON lr.metric_id = m.metric_id;

        CREATE OR REPLACE VIEW analytics.bigeye_engineering_issue_age AS
        SELECT
          COALESCE(issue_current_status, 'unknown') AS issue_status,
          COUNT(*)::int AS issues,
          AVG(EXTRACT(EPOCH FROM (NOW() - COALESCE(issue_created_at::timestamptz, NOW()))) / 3600.0)::numeric(12,2) AS avg_age_hours,
          MAX(EXTRACT(EPOCH FROM (NOW() - COALESCE(issue_created_at::timestamptz, NOW()))) / 3600.0)::numeric(12,2) AS max_age_hours
        FROM bigeye.dim_issue
        WHERE LOWER(COALESCE(issue_current_status, '')) NOT IN ('closed', 'resolved')
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_engineering_issue_backlog_trend_30d AS
        SELECT
          date_trunc('day', COALESCE(issue_created_at::timestamptz, NOW()))::date AS issue_day,
          COALESCE(issue_current_status, 'unknown') AS issue_status,
          COUNT(*)::int AS issues_created
        FROM bigeye.dim_issue
        WHERE COALESCE(issue_created_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
        GROUP BY 1, 2;

        CREATE OR REPLACE VIEW analytics.bigeye_engineering_delta_reliability_30d AS
        SELECT
          COALESCE(delta_name, delta_id) AS delta_name,
          COUNT(*)::int AS runs,
          SUM(COALESCE(total_metric_count::int, 0))::int AS total_metrics_evaluated,
          SUM(COALESCE(failed_metric_count::int, 0))::int AS failed_metrics_total,
          ROUND(
            (SUM(COALESCE(failed_metric_count::numeric, 0)) / NULLIF(SUM(COALESCE(total_metric_count::numeric, 0)), 0)) * 100,
            2
          ) AS failed_metric_rate_pct,
          MAX(COALESCE(delta_metric_run_at::timestamptz, NOW())) AS last_run_at
        FROM bigeye.fact_delta_run
        WHERE COALESCE(delta_metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_management_workspace_health AS
        WITH latest_month AS (
          SELECT MAX(metric_run_month) AS metric_run_month
          FROM bigeye.agg_workspace_monthly
        )
        SELECT
          a.workspace_id,
          a.workspace_name,
          a.metric_run_month,
          a.cnt_metric_runs,
          a.cntd_metrics,
          a.cntd_datasets,
          a.{billable_metric_runs_col} AS cntd_billable_metric_runs,
          a.{billable_datasets_col} AS cntd_billable_datasets,
          ROUND((a.{billable_datasets_col}::numeric / NULLIF(a.cntd_datasets, 0)) * 100, 2) AS billable_dataset_coverage_pct,
          ROUND((a.{billable_metric_runs_col}::numeric / NULLIF(a.cnt_metric_runs, 0)) * 100, 2) AS billable_run_coverage_pct,
          ROUND(
            (
              COALESCE((a.{billable_datasets_col}::numeric / NULLIF(a.cntd_datasets, 0)) * 100, 0) * 0.45
              + COALESCE((a.{billable_metric_runs_col}::numeric / NULLIF(a.cnt_metric_runs, 0)) * 100, 0) * 0.45
              + LEAST(COALESCE(a.cnt_metric_runs, 0)::numeric / 1000 * 100, 100) * 0.10
            ),
            2
          ) AS monitoring_health_score
        FROM bigeye.agg_workspace_monthly a
        JOIN latest_month lm ON lm.metric_run_month = a.metric_run_month;

        CREATE OR REPLACE VIEW analytics.bigeye_management_health_trend_monthly AS
        SELECT
          to_date(LEFT(metric_run_month::text, 7) || '-01', 'YYYY-MM-DD') AS metric_run_month_date,
          SUM(cnt_metric_runs)::int AS cnt_metric_runs,
          SUM(cntd_datasets)::int AS cntd_datasets,
          SUM({billable_metric_runs_col})::int AS cntd_billable_metric_runs,
          SUM({billable_datasets_col})::int AS cntd_billable_datasets,
          ROUND(
            (
              COALESCE((SUM({billable_datasets_col})::numeric / NULLIF(SUM(cntd_datasets)::numeric, 0)) * 100, 0) * 0.45
              + COALESCE((SUM({billable_metric_runs_col})::numeric / NULLIF(SUM(cnt_metric_runs)::numeric, 0)) * 100, 0) * 0.45
              + LEAST(SUM(cnt_metric_runs)::numeric / 1000 * 100, 100) * 0.10
            ),
            2
          ) AS monitoring_health_score
        FROM bigeye.agg_workspace_monthly
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_management_monitoring_footprint AS
        SELECT
          COALESCE(workspace_name, workspace_id) AS workspace,
          COALESCE(source_name, source_id) AS source,
          COALESCE(schema_name, schema_id) AS schema_name,
          COUNT(DISTINCT dataset_id)::int AS datasets_monitored,
          COUNT(DISTINCT metric_id)::int AS metrics_monitored,
          SUM(CASE WHEN COALESCE(metric_is_deployed, false) THEN 1 ELSE 0 END)::int AS metrics_deployed,
          SUM(CASE WHEN COALESCE(is_muted, false) THEN 1 ELSE 0 END)::int AS metrics_muted
        FROM bigeye.dim_metric
        GROUP BY 1, 2, 3;

        CREATE OR REPLACE VIEW analytics.bigeye_governance_metric_ownership AS
        SELECT
          COALESCE(workspace_name, workspace_id) AS workspace,
          COALESCE(metric_created_by_id, 'unassigned') AS metric_created_by_id,
          COUNT(*)::int AS metrics_owned,
          SUM(CASE WHEN COALESCE(is_muted, false) THEN 1 ELSE 0 END)::int AS muted_metrics,
          SUM(CASE WHEN metric_deleted_at IS NOT NULL THEN 1 ELSE 0 END)::int AS deleted_metrics,
          ROUND(
            (SUM(CASE WHEN COALESCE(is_muted, false) THEN 1 ELSE 0 END)::numeric / NULLIF(COUNT(*), 0)) * 100,
            2
          ) AS muted_pct
        FROM bigeye.dim_metric
        GROUP BY 1, 2;

        CREATE OR REPLACE VIEW analytics.bigeye_governance_collection_coverage AS
        SELECT
          COALESCE(c.workspace_id, cm.workspace_id) AS workspace_id,
          COALESCE(c.collection_name, c.collection_id, 'unknown') AS collection_name,
          COUNT(DISTINCT cm.metric_id)::int AS metrics_in_collection
        FROM bigeye.dim_collection c
        LEFT JOIN bigeye.fact_collection_metric cm ON cm.collection_id = c.collection_id
        GROUP BY 1, 2;

        CREATE OR REPLACE VIEW analytics.bigeye_governance_rct_column_profile AS
        SELECT
          COALESCE(NULLIF(TRIM(rct_column), ''), '(unknown)') AS rct_column,
          COUNT(DISTINCT metric_id)::int AS metric_count
        FROM bigeye.dim_metric
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_data_freshness AS
        SELECT 'DIM_METRIC'::text AS object_name, MAX(_loaded_at_ts::timestamptz) AS latest_loaded_at FROM bigeye.dim_metric
        UNION ALL
        SELECT 'FACT_METRIC_RUN'::text AS object_name, MAX(_loaded_at_ts::timestamptz) AS latest_loaded_at FROM bigeye.fact_metric_run
        UNION ALL
        SELECT 'DIM_ISSUE'::text AS object_name, MAX(_loaded_at_ts::timestamptz) AS latest_loaded_at FROM bigeye.dim_issue
        UNION ALL
        SELECT 'DIM_COLLECTION'::text AS object_name, MAX(_loaded_at_ts::timestamptz) AS latest_loaded_at FROM bigeye.dim_collection
        UNION ALL
        SELECT 'FACT_COLLECTION_METRIC'::text AS object_name, MAX(_loaded_at_ts::timestamptz) AS latest_loaded_at FROM bigeye.fact_collection_metric
        UNION ALL
        SELECT 'DIM_DELTA'::text AS object_name, MAX(_loaded_at_ts::timestamptz) AS latest_loaded_at FROM bigeye.dim_delta
        UNION ALL
        SELECT 'FACT_DELTA_RUN'::text AS object_name, MAX(_loaded_at_ts::timestamptz) AS latest_loaded_at FROM bigeye.fact_delta_run
        UNION ALL
        SELECT 'AGG_WORKSPACE_MONTHLY'::text AS object_name, MAX(_loaded_at_ts::timestamptz) AS latest_loaded_at FROM bigeye.agg_workspace_monthly;

        CREATE OR REPLACE VIEW analytics.bigeye_data_daily_volume_30d AS
        SELECT
          date_trunc('day', COALESCE(metric_run_at::timestamptz, NOW()))::date AS run_day,
          COUNT(*)::int AS metric_runs,
          COUNT(DISTINCT metric_id)::int AS distinct_metrics,
          COUNT(DISTINCT COALESCE(workspace_name, workspace_id))::int AS distinct_workspaces,
          SUM(COALESCE(rows_scanned, 0))::bigint AS rows_scanned,
          SUM(COALESCE(rows_matched, 0))::bigint AS rows_matched
        FROM bigeye.fact_metric_run
        WHERE COALESCE(metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_dataops_pipeline_status_trend_30d AS
        SELECT
          date_trunc('day', started_at)::date AS run_day,
          COALESCE(status, 'unknown') AS status,
          COUNT(*)::int AS runs,
          SUM(COALESCE(rows_in_batch, 0))::bigint AS rows_in_batch,
          SUM(COALESCE(rows_in_target, 0))::bigint AS rows_in_target
        FROM analytics.pipeline_runs
        WHERE pipeline_name LIKE 'bigeye%'
          AND started_at >= NOW() - INTERVAL '30 days'
        GROUP BY 1, 2;

        CREATE OR REPLACE VIEW analytics.bigeye_pm_backlog_flow_30d AS
        WITH days AS (
          SELECT generate_series(
            date_trunc('day', NOW() - INTERVAL '29 days')::date,
            date_trunc('day', NOW())::date,
            INTERVAL '1 day'
          )::date AS issue_day
        ),
        created_issues AS (
          SELECT
            date_trunc('day', COALESCE(issue_created_at::timestamptz, NOW()))::date AS issue_day,
            COUNT(*)::int AS issues_created
          FROM bigeye.dim_issue
          WHERE COALESCE(issue_created_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
          GROUP BY 1
        ),
        closed_issues AS (
          SELECT
            date_trunc('day', issue_closed_at::timestamptz)::date AS issue_day,
            COUNT(*)::int AS issues_closed
          FROM bigeye.dim_issue
          WHERE issue_closed_at IS NOT NULL
            AND issue_closed_at::timestamptz >= NOW() - INTERVAL '30 days'
          GROUP BY 1
        )
        SELECT
          d.issue_day,
          COALESCE(c.issues_created, 0)::int AS issues_created,
          COALESCE(cl.issues_closed, 0)::int AS issues_closed,
          (COALESCE(c.issues_created, 0) - COALESCE(cl.issues_closed, 0))::int AS net_backlog_delta,
          SUM(COALESCE(c.issues_created, 0) - COALESCE(cl.issues_closed, 0))
            OVER (ORDER BY d.issue_day ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)::int
            AS net_backlog_delta_rolling_30d
        FROM days d
        LEFT JOIN created_issues c ON c.issue_day = d.issue_day
        LEFT JOIN closed_issues cl ON cl.issue_day = d.issue_day
        ORDER BY d.issue_day;

        CREATE OR REPLACE VIEW analytics.bigeye_pm_issue_ack_breach_7d AS
        WITH days AS (
          SELECT generate_series(
            date_trunc('day', NOW() - INTERVAL '6 days')::date,
            date_trunc('day', NOW())::date,
            INTERVAL '1 day'
          )::date AS issue_day
        ),
        issues AS (
          SELECT
            date_trunc('day', COALESCE(issue_created_at::timestamptz, NOW()))::date AS issue_day,
            COALESCE(issue_created_at::timestamptz, NOW()) AS issue_created_at,
            {issue_acked_at_expr} AS issue_acked_at
          FROM bigeye.dim_issue
          WHERE COALESCE(issue_created_at::timestamptz, NOW()) >= NOW() - INTERVAL '7 days'
        ),
        agg AS (
          SELECT
            issue_day,
            COUNT(*)::int AS new_issues,
            SUM(
              CASE
                WHEN issue_acked_at IS NOT NULL
                  AND issue_acked_at <= issue_created_at + INTERVAL '24 hours'
                THEN 1 ELSE 0
              END
            )::int AS issues_acked_within_sla,
            SUM(
              CASE
                WHEN issue_acked_at IS NULL
                  OR issue_acked_at > issue_created_at + INTERVAL '24 hours'
                THEN 1 ELSE 0
              END
            )::int AS issues_not_acked_within_sla
          FROM issues
          GROUP BY 1
        )
        SELECT
          d.issue_day,
          COALESCE(a.new_issues, 0)::int AS new_issues,
          COALESCE(a.issues_acked_within_sla, 0)::int AS issues_acked_within_sla,
          COALESCE(a.issues_not_acked_within_sla, 0)::int AS issues_not_acked_within_sla,
          ROUND(
            (COALESCE(a.issues_not_acked_within_sla, 0)::numeric / NULLIF(COALESCE(a.new_issues, 0), 0)) * 100,
            2
          ) AS ack_breach_pct
        FROM days d
        LEFT JOIN agg a ON a.issue_day = d.issue_day
        ORDER BY d.issue_day;

        CREATE OR REPLACE VIEW analytics.bigeye_sa_pipeline_success_rate_30d AS
        WITH base AS (
          SELECT
            date_trunc('day', started_at)::date AS run_day,
            pipeline_name,
            LOWER(COALESCE(status, 'unknown')) AS status
          FROM analytics.pipeline_runs
          WHERE pipeline_name LIKE 'bigeye%'
            AND started_at >= NOW() - INTERVAL '30 days'
        )
        SELECT
          run_day,
          pipeline_name,
          COUNT(*)::int AS total_runs,
          SUM(CASE WHEN status IN ('success', 'succeeded', 'completed') THEN 1 ELSE 0 END)::int AS successful_runs,
          SUM(CASE WHEN status NOT IN ('success', 'succeeded', 'completed') THEN 1 ELSE 0 END)::int AS non_successful_runs,
          ROUND(
            (SUM(CASE WHEN status IN ('success', 'succeeded', 'completed') THEN 1 ELSE 0 END)::numeric / NULLIF(COUNT(*), 0)) * 100,
            2
          ) AS pipeline_success_rate_pct
        FROM base
        GROUP BY 1, 2;

        CREATE OR REPLACE VIEW analytics.bigeye_it_enterprise_risk_index AS
        WITH recent_runs AS (
          SELECT
            COALESCE(m.workspace_name, m.workspace_id) AS workspace,
            COUNT(*)::int AS total_runs,
            SUM(CASE WHEN LOWER(COALESCE(f.metric_run_status, '')) IN ('failed', 'error') THEN 1 ELSE 0 END)::int AS failed_runs
          FROM bigeye.fact_metric_run f
          LEFT JOIN bigeye.dim_metric m ON m.metric_id = f.metric_id
          WHERE COALESCE(f.metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
          GROUP BY 1
        ),
        metric_staleness AS (
          WITH last_run AS (
            SELECT
              metric_id,
              MAX(metric_run_at::timestamptz) AS last_run_at
            FROM bigeye.fact_metric_run
            GROUP BY metric_id
          )
          SELECT
            COALESCE(m.workspace_name, m.workspace_id) AS workspace,
            COUNT(*)::int AS metrics_total,
            SUM(
              CASE
                WHEN lr.last_run_at IS NULL OR lr.last_run_at < NOW() - INTERVAL '30 days'
                THEN 1 ELSE 0
              END
            )::int AS stale_metrics,
            SUM(CASE WHEN COALESCE(m.is_muted, false) THEN 1 ELSE 0 END)::int AS muted_metrics
          FROM bigeye.dim_metric m
          LEFT JOIN last_run lr ON lr.metric_id = m.metric_id
          GROUP BY 1
        ),
        open_incidents AS (
          SELECT
            COALESCE(m.workspace_name, i.workspace_id) AS workspace,
            SUM(
              CASE
                WHEN LOWER(COALESCE(i.issue_current_status, '')) NOT IN ('closed', 'resolved')
                  AND {issue_incident_expr}
                THEN 1 ELSE 0
              END
            )::int AS open_incident_count,
            SUM(
              CASE
                WHEN LOWER(COALESCE(i.issue_current_status, '')) NOT IN ('closed', 'resolved')
                  AND {issue_incident_expr}
                THEN {issue_impacted_expr} ELSE 0
              END
            )::int AS impacted_objects_total,
            SUM(
              CASE
                WHEN LOWER(COALESCE(i.issue_current_status, '')) NOT IN ('closed', 'resolved')
                  AND {issue_incident_expr}
                  AND {issue_root_cause_expr}
                THEN 1 ELSE 0
              END
            )::int AS root_cause_incident_count
          FROM bigeye.dim_issue i
          LEFT JOIN bigeye.dim_metric m ON m.metric_id = i.metric_id
          GROUP BY 1
        )
        SELECT
          COALESCE(ms.workspace, rr.workspace, oi.workspace) AS workspace,
          COALESCE(rr.total_runs, 0)::int AS total_runs_30d,
          COALESCE(rr.failed_runs, 0)::int AS failed_runs_30d,
          ROUND((COALESCE(rr.failed_runs, 0)::numeric / NULLIF(COALESCE(rr.total_runs, 0), 0)) * 100, 2) AS failure_rate_pct,
          COALESCE(ms.metrics_total, 0)::int AS metrics_total,
          COALESCE(ms.stale_metrics, 0)::int AS stale_metrics,
          ROUND((COALESCE(ms.stale_metrics, 0)::numeric / NULLIF(COALESCE(ms.metrics_total, 0), 0)) * 100, 2) AS stale_metric_pct,
          COALESCE(ms.muted_metrics, 0)::int AS muted_metrics,
          ROUND((COALESCE(ms.muted_metrics, 0)::numeric / NULLIF(COALESCE(ms.metrics_total, 0), 0)) * 100, 2) AS muted_metric_pct,
          COALESCE(oi.open_incident_count, 0)::int AS open_incident_count,
          COALESCE(oi.impacted_objects_total, 0)::int AS impacted_objects_total,
          COALESCE(oi.root_cause_incident_count, 0)::int AS root_cause_incident_count,
          ROUND(
            LEAST(
              COALESCE(ROUND((COALESCE(rr.failed_runs, 0)::numeric / NULLIF(COALESCE(rr.total_runs, 0), 0)) * 100, 2), 0) * 0.40
              + COALESCE(ROUND((COALESCE(ms.stale_metrics, 0)::numeric / NULLIF(COALESCE(ms.metrics_total, 0), 0)) * 100, 2), 0) * 0.25
              + COALESCE(ROUND((COALESCE(ms.muted_metrics, 0)::numeric / NULLIF(COALESCE(ms.metrics_total, 0), 0)) * 100, 2), 0) * 0.20
              + LEAST(COALESCE(oi.open_incident_count, 0)::numeric * 15, 100) * 0.15,
              100
            ),
            2
          ) AS enterprise_risk_index
        FROM metric_staleness ms
        FULL OUTER JOIN recent_runs rr ON rr.workspace = ms.workspace
        FULL OUTER JOIN open_incidents oi ON oi.workspace = COALESCE(ms.workspace, rr.workspace);

        CREATE OR REPLACE VIEW analytics.bigeye_it_workspace_risk_index AS
        SELECT
          workspace,
          total_runs_30d,
          failed_runs_30d,
          failure_rate_pct,
          metrics_total,
          stale_metrics,
          stale_metric_pct,
          muted_metrics,
          muted_metric_pct,
          open_incident_count,
          impacted_objects_total,
          root_cause_incident_count,
          enterprise_risk_index AS workspace_risk_index
        FROM analytics.bigeye_it_enterprise_risk_index;

        CREATE OR REPLACE VIEW analytics.bigeye_es_monitor_change_churn_30d AS
        SELECT
          r.metric_id,
          COALESCE(m.workspace_name, r.workspace_name, m.workspace_id, r.workspace_id) AS workspace,
          COALESCE(m.dataset_name, r.dataset_name, m.dataset_id, r.dataset_id) AS dataset,
          COALESCE(m.metric_name, m.metric_given_name, r.metric_name, r.metric_id) AS metric_name,
          COUNT(DISTINCT r.rev_id)::int AS revision_events_30d,
          COUNT(DISTINCT COALESCE(r.revision_type, 'unknown'))::int AS revision_type_count,
          MAX(COALESCE(r.revision_timestamp::timestamptz, r.created_at::timestamptz, r.updated_at::timestamptz)) AS last_revision_at
        FROM bigeye.fact_metric_revision_history r
        LEFT JOIN bigeye.dim_metric m ON m.metric_id = r.metric_id
        WHERE COALESCE(r.revision_timestamp::timestamptz, r.created_at::timestamptz, r.updated_at::timestamptz, NOW())
              >= NOW() - INTERVAL '30 days'
          AND COALESCE(m.metric_deleted_at, r.deleted_at) IS NULL
        GROUP BY 1, 2, 3, 4;

        CREATE OR REPLACE VIEW analytics.bigeye_se_monitor_repeat_failure_30d AS
        SELECT
          f.metric_id,
          COALESCE(m.workspace_name, m.workspace_id) AS workspace,
          COALESCE(m.dataset_name, m.dataset_id) AS dataset,
          COALESCE(m.metric_name, m.metric_given_name, f.metric_id) AS metric_name,
          COALESCE(NULLIF(TRIM(f.metric_run_failure_reason), ''), 'unknown') AS metric_run_failure_reason,
          COUNT(*)::int AS failed_runs_30d,
          COUNT(DISTINCT date_trunc('day', COALESCE(f.metric_run_at::timestamptz, NOW()))::date)::int AS failed_days_30d,
          MAX(COALESCE(f.metric_run_at::timestamptz, NOW())) AS last_failed_at,
          CASE WHEN COUNT(*) >= 5 THEN true ELSE false END AS is_repeat_failure
        FROM bigeye.fact_metric_run f
        LEFT JOIN bigeye.dim_metric m ON m.metric_id = f.metric_id
        WHERE COALESCE(f.metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
          AND LOWER(COALESCE(f.metric_run_status, '')) IN ('failed', 'error')
        GROUP BY 1, 2, 3, 4, 5;

        DROP VIEW IF EXISTS analytics.bigeye_v2_it_director_narrative;
        DROP VIEW IF EXISTS analytics.bigeye_v2_it_director_scorecard;
        DROP VIEW IF EXISTS analytics.bigeye_v2_it_trusted_coverage_score;
        DROP VIEW IF EXISTS analytics.bigeye_v2_it_workspace_risk_index;
        DROP VIEW IF EXISTS analytics.bigeye_v2_it_enterprise_risk_index;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_it_enterprise_risk_index AS
        SELECT
          workspace,
          total_runs_30d,
          failed_runs_30d,
          failure_rate_pct,
          metrics_total,
          stale_metrics,
          stale_metric_pct,
          muted_metrics,
          muted_metric_pct,
          open_incident_count,
          impacted_objects_total,
          root_cause_incident_count,
          enterprise_risk_index,
          CASE
            WHEN enterprise_risk_index >= 60 THEN 'red'
            WHEN enterprise_risk_index >= 35 THEN 'amber'
            ELSE 'green'
          END AS risk_status
        FROM analytics.bigeye_it_enterprise_risk_index;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_it_workspace_risk_index AS
        SELECT
          workspace,
          total_runs_30d,
          failed_runs_30d,
          failure_rate_pct,
          metrics_total,
          stale_metrics,
          stale_metric_pct,
          muted_metrics,
          muted_metric_pct,
          open_incident_count,
          impacted_objects_total,
          root_cause_incident_count,
          enterprise_risk_index AS workspace_risk_index,
          risk_status
        FROM analytics.bigeye_v2_it_enterprise_risk_index;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_it_trusted_coverage_score AS
        WITH workspace_health AS (
          SELECT
            COALESCE(workspace_name, workspace_id) AS workspace,
            billable_dataset_coverage_pct,
            billable_run_coverage_pct
          FROM analytics.bigeye_management_workspace_health
        ),
        last_run AS (
          SELECT
            metric_id,
            MAX(metric_run_at::timestamptz) AS last_run_at
          FROM bigeye.fact_metric_run
          GROUP BY 1
        ),
        freshness AS (
          SELECT
            COALESCE(m.workspace_name, m.workspace_id) AS workspace,
            COUNT(*)::int AS metrics_total,
            SUM(CASE WHEN lr.last_run_at >= NOW() - INTERVAL '7 days' THEN 1 ELSE 0 END)::int AS metrics_run_7d
          FROM bigeye.dim_metric m
          LEFT JOIN last_run lr ON lr.metric_id = m.metric_id
          GROUP BY 1
        ),
        governance AS (
          SELECT
            COALESCE(workspace_name, workspace_id) AS workspace,
            COUNT(*)::int AS metrics_total,
            SUM(
              CASE
                WHEN NULLIF(TRIM(COALESCE(metric_created_by_id::text, '')), '') IS NULL
                THEN 1 ELSE 0
              END
            )::int AS unassigned_metrics,
            SUM(CASE WHEN COALESCE(is_muted, false) THEN 1 ELSE 0 END)::int AS muted_metrics
          FROM bigeye.dim_metric
          GROUP BY 1
        )
        SELECT
          COALESCE(wh.workspace, f.workspace, g.workspace, r.workspace) AS workspace,
          COALESCE(wh.billable_dataset_coverage_pct, 0)::numeric(12,2) AS billable_dataset_coverage_pct,
          COALESCE(wh.billable_run_coverage_pct, 0)::numeric(12,2) AS billable_run_coverage_pct,
          ROUND((COALESCE(f.metrics_run_7d, 0)::numeric / NULLIF(COALESCE(f.metrics_total, 0), 0)) * 100, 2) AS freshness_active_pct,
          ROUND((1 - (COALESCE(g.unassigned_metrics, 0)::numeric / NULLIF(COALESCE(g.metrics_total, 0), 0))) * 100, 2) AS ownership_coverage_pct,
          ROUND((1 - (COALESCE(g.muted_metrics, 0)::numeric / NULLIF(COALESCE(g.metrics_total, 0), 0))) * 100, 2) AS unmuted_metric_pct,
          COALESCE(r.enterprise_risk_index, 0)::numeric(12,2) AS enterprise_risk_index,
          ROUND(
            LEAST(
              COALESCE(wh.billable_dataset_coverage_pct, 0) * 0.35
              + COALESCE(wh.billable_run_coverage_pct, 0) * 0.25
              + COALESCE((COALESCE(f.metrics_run_7d, 0)::numeric / NULLIF(COALESCE(f.metrics_total, 0), 0)) * 100, 0) * 0.20
              + COALESCE((1 - (COALESCE(g.unassigned_metrics, 0)::numeric / NULLIF(COALESCE(g.metrics_total, 0), 0))) * 100, 0) * 0.10
              + COALESCE((1 - (COALESCE(g.muted_metrics, 0)::numeric / NULLIF(COALESCE(g.metrics_total, 0), 0))) * 100, 0) * 0.10,
              100
            ),
            2
          ) AS trusted_coverage_score,
          CASE
            WHEN ROUND(
              LEAST(
                COALESCE(wh.billable_dataset_coverage_pct, 0) * 0.35
                + COALESCE(wh.billable_run_coverage_pct, 0) * 0.25
                + COALESCE((COALESCE(f.metrics_run_7d, 0)::numeric / NULLIF(COALESCE(f.metrics_total, 0), 0)) * 100, 0) * 0.20
                + COALESCE((1 - (COALESCE(g.unassigned_metrics, 0)::numeric / NULLIF(COALESCE(g.metrics_total, 0), 0))) * 100, 0) * 0.10
                + COALESCE((1 - (COALESCE(g.muted_metrics, 0)::numeric / NULLIF(COALESCE(g.metrics_total, 0), 0))) * 100, 0) * 0.10,
                100
              ),
              2
            ) >= 85 THEN 'green'
            WHEN ROUND(
              LEAST(
                COALESCE(wh.billable_dataset_coverage_pct, 0) * 0.35
                + COALESCE(wh.billable_run_coverage_pct, 0) * 0.25
                + COALESCE((COALESCE(f.metrics_run_7d, 0)::numeric / NULLIF(COALESCE(f.metrics_total, 0), 0)) * 100, 0) * 0.20
                + COALESCE((1 - (COALESCE(g.unassigned_metrics, 0)::numeric / NULLIF(COALESCE(g.metrics_total, 0), 0))) * 100, 0) * 0.10
                + COALESCE((1 - (COALESCE(g.muted_metrics, 0)::numeric / NULLIF(COALESCE(g.metrics_total, 0), 0))) * 100, 0) * 0.10,
                100
              ),
              2
            ) >= 70 THEN 'amber'
            ELSE 'red'
          END AS trusted_coverage_status
        FROM workspace_health wh
        FULL OUTER JOIN freshness f ON f.workspace = wh.workspace
        FULL OUTER JOIN governance g ON g.workspace = COALESCE(wh.workspace, f.workspace)
        FULL OUTER JOIN analytics.bigeye_v2_it_enterprise_risk_index r ON r.workspace = COALESCE(wh.workspace, f.workspace, g.workspace);

        CREATE OR REPLACE VIEW analytics.bigeye_v2_it_governance_drift_rate_30d AS
        WITH base_metrics AS (
          SELECT
            COALESCE(workspace_name, workspace_id) AS workspace,
            COUNT(*)::int AS metrics_total,
            SUM(
              CASE
                WHEN NULLIF(TRIM(COALESCE(metric_created_by_id::text, '')), '') IS NULL
                THEN 1 ELSE 0
              END
            )::int AS unassigned_metrics,
            SUM(CASE WHEN COALESCE(is_muted, false) THEN 1 ELSE 0 END)::int AS muted_metrics
          FROM bigeye.dim_metric
          GROUP BY 1
        ),
        {revision_events_cte}
        combined AS (
          SELECT
            COALESCE(b.workspace, r.workspace) AS workspace,
            COALESCE(b.metrics_total, 0)::int AS metrics_total,
            COALESCE(b.unassigned_metrics, 0)::int AS unassigned_metrics,
            COALESCE(b.muted_metrics, 0)::int AS muted_metrics,
            COALESCE(r.revision_events_30d, 0)::int AS revision_events_30d
          FROM base_metrics b
          FULL OUTER JOIN revision_events r ON r.workspace = b.workspace
        )
        SELECT
          workspace,
          metrics_total,
          unassigned_metrics,
          ROUND((unassigned_metrics::numeric / NULLIF(metrics_total, 0)) * 100, 2) AS unassigned_metric_pct,
          muted_metrics,
          ROUND((muted_metrics::numeric / NULLIF(metrics_total, 0)) * 100, 2) AS muted_metric_pct,
          revision_events_30d,
          ROUND(LEAST((revision_events_30d::numeric / NULLIF(metrics_total, 0)) * 100, 100), 2) AS revision_event_rate_pct,
          ROUND(
            LEAST(
              COALESCE((unassigned_metrics::numeric / NULLIF(metrics_total, 0)) * 100, 0) * 0.40
              + COALESCE((muted_metrics::numeric / NULLIF(metrics_total, 0)) * 100, 0) * 0.35
              + LEAST(COALESCE((revision_events_30d::numeric / NULLIF(metrics_total, 0)) * 100, 0), 100) * 0.25,
              100
            ),
            2
          ) AS governance_drift_rate_pct,
          CASE
            WHEN ROUND(
              LEAST(
                COALESCE((unassigned_metrics::numeric / NULLIF(metrics_total, 0)) * 100, 0) * 0.40
                + COALESCE((muted_metrics::numeric / NULLIF(metrics_total, 0)) * 100, 0) * 0.35
                + LEAST(COALESCE((revision_events_30d::numeric / NULLIF(metrics_total, 0)) * 100, 0), 100) * 0.25,
                100
              ),
              2
            ) > 10 THEN 'red'
            WHEN ROUND(
              LEAST(
                COALESCE((unassigned_metrics::numeric / NULLIF(metrics_total, 0)) * 100, 0) * 0.40
                + COALESCE((muted_metrics::numeric / NULLIF(metrics_total, 0)) * 100, 0) * 0.35
                + LEAST(COALESCE((revision_events_30d::numeric / NULLIF(metrics_total, 0)) * 100, 0), 100) * 0.25,
                100
              ),
              2
            ) >= 5 THEN 'amber'
            ELSE 'green'
          END AS drift_status
        FROM combined;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_pm_backlog_flow_30d AS
        SELECT
          issue_day,
          issues_created,
          issues_closed,
          net_backlog_delta,
          net_backlog_delta_rolling_30d,
          CASE
            WHEN net_backlog_delta > 5 THEN 'red'
            WHEN net_backlog_delta > 0 THEN 'amber'
            ELSE 'green'
          END AS backlog_status
        FROM analytics.bigeye_pm_backlog_flow_30d;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_pm_issue_ack_breach_pct_7d AS
        SELECT
          issue_day,
          new_issues,
          issues_acked_within_sla,
          issues_not_acked_within_sla,
          ack_breach_pct,
          CASE
            WHEN ack_breach_pct > 10 THEN 'red'
            WHEN ack_breach_pct >= 5 THEN 'amber'
            ELSE 'green'
          END AS ack_sla_status
        FROM analytics.bigeye_pm_issue_ack_breach_7d;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_pm_issue_close_breach_pct_30d AS
        WITH issue_scope AS (
          SELECT
            COALESCE(m.workspace_name, i.workspace_id) AS workspace,
            COALESCE(i.issue_created_at::timestamptz, NOW()) AS issue_created_at,
            i.issue_closed_at::timestamptz AS issue_closed_at
          FROM bigeye.dim_issue i
          LEFT JOIN bigeye.dim_metric m ON m.metric_id = i.metric_id
          WHERE COALESCE(i.issue_created_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
        )
        SELECT
          workspace,
          COUNT(*)::int AS issues_in_scope,
          SUM(
            CASE
              WHEN issue_closed_at IS NOT NULL
                AND issue_closed_at <= issue_created_at + INTERVAL '7 days'
              THEN 1 ELSE 0
            END
          )::int AS issues_closed_within_sla,
          SUM(
            CASE
              WHEN issue_closed_at IS NOT NULL
                AND issue_closed_at > issue_created_at + INTERVAL '7 days'
              THEN 1 ELSE 0
            END
          )::int AS issues_closed_after_sla,
          SUM(
            CASE
              WHEN issue_closed_at IS NULL
                AND issue_created_at < NOW() - INTERVAL '7 days'
              THEN 1 ELSE 0
            END
          )::int AS issues_open_over_sla,
          ROUND(
            (
              (
                SUM(
                  CASE
                    WHEN issue_closed_at IS NOT NULL
                      AND issue_closed_at > issue_created_at + INTERVAL '7 days'
                    THEN 1 ELSE 0
                  END
                )
                + SUM(
                  CASE
                    WHEN issue_closed_at IS NULL
                      AND issue_created_at < NOW() - INTERVAL '7 days'
                    THEN 1 ELSE 0
                  END
                )
              )::numeric / NULLIF(COUNT(*), 0)
            ) * 100,
            2
          ) AS close_breach_pct,
          CASE
            WHEN ROUND(
              (
                (
                  SUM(
                    CASE
                      WHEN issue_closed_at IS NOT NULL
                        AND issue_closed_at > issue_created_at + INTERVAL '7 days'
                      THEN 1 ELSE 0
                    END
                  )
                  + SUM(
                    CASE
                      WHEN issue_closed_at IS NULL
                        AND issue_created_at < NOW() - INTERVAL '7 days'
                      THEN 1 ELSE 0
                    END
                  )
                )::numeric / NULLIF(COUNT(*), 0)
              ) * 100,
              2
            ) > 15 THEN 'red'
            WHEN ROUND(
              (
                (
                  SUM(
                    CASE
                      WHEN issue_closed_at IS NOT NULL
                        AND issue_closed_at > issue_created_at + INTERVAL '7 days'
                      THEN 1 ELSE 0
                    END
                  )
                  + SUM(
                    CASE
                      WHEN issue_closed_at IS NULL
                        AND issue_created_at < NOW() - INTERVAL '7 days'
                      THEN 1 ELSE 0
                    END
                  )
                )::numeric / NULLIF(COUNT(*), 0)
              ) * 100,
              2
            ) >= 8 THEN 'amber'
            ELSE 'green'
          END AS close_sla_status
        FROM issue_scope
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_pm_incident_impact_backlog AS
        SELECT
          COALESCE(m.workspace_name, i.workspace_id) AS workspace,
          i.issue_id,
          COALESCE(i.issue_current_status, 'unknown') AS issue_status,
          COALESCE(m.dataset_name, m.dataset_id, '(unknown)') AS dataset,
          EXTRACT(EPOCH FROM (NOW() - COALESCE(i.issue_created_at::timestamptz, NOW()))) / 3600.0 AS age_hours,
          {issue_priority_expr}::numeric(12,2) AS priority_score_numeric,
          {issue_impacted_expr} AS impacted_objects,
          {issue_incident_expr} AS is_incident,
          {issue_root_cause_expr} AS is_root_cause,
          ROUND(
            (
              {issue_priority_expr} * 6
              + ({issue_impacted_expr}::numeric * 4)
              + LEAST(EXTRACT(EPOCH FROM (NOW() - COALESCE(i.issue_created_at::timestamptz, NOW()))) / 3600.0 / 24.0, 30) * 1.5
              + CASE WHEN {issue_incident_expr} THEN 20 ELSE 0 END
              + CASE WHEN {issue_root_cause_expr} THEN 10 ELSE 0 END
            ),
            2
          ) AS weighted_backlog_score,
          CASE
            WHEN (
              {issue_priority_expr} * 6
              + ({issue_impacted_expr}::numeric * 4)
              + LEAST(EXTRACT(EPOCH FROM (NOW() - COALESCE(i.issue_created_at::timestamptz, NOW()))) / 3600.0 / 24.0, 30) * 1.5
              + CASE WHEN {issue_incident_expr} THEN 20 ELSE 0 END
              + CASE WHEN {issue_root_cause_expr} THEN 10 ELSE 0 END
            ) >= 75 THEN 'red'
            WHEN (
              {issue_priority_expr} * 6
              + ({issue_impacted_expr}::numeric * 4)
              + LEAST(EXTRACT(EPOCH FROM (NOW() - COALESCE(i.issue_created_at::timestamptz, NOW()))) / 3600.0 / 24.0, 30) * 1.5
              + CASE WHEN {issue_incident_expr} THEN 20 ELSE 0 END
              + CASE WHEN {issue_root_cause_expr} THEN 10 ELSE 0 END
            ) >= 40 THEN 'amber'
            ELSE 'green'
          END AS impact_status
        FROM bigeye.dim_issue i
        LEFT JOIN bigeye.dim_metric m ON m.metric_id = i.metric_id
        WHERE LOWER(COALESCE(i.issue_current_status, '')) NOT IN ('closed', 'resolved');

        CREATE OR REPLACE VIEW analytics.bigeye_v2_es_monitor_change_churn_30d AS
        WITH active_metrics AS (
          SELECT
            COALESCE(workspace_name, workspace_id) AS workspace,
            COUNT(*)::int AS active_metric_count
          FROM bigeye.dim_metric
          WHERE metric_deleted_at IS NULL
          GROUP BY 1
        ),
        changed AS (
          SELECT
            workspace,
            COUNT(DISTINCT metric_id)::int AS changed_metrics_30d,
            SUM(revision_events_30d)::int AS revision_events_30d
          FROM analytics.bigeye_es_monitor_change_churn_30d
          GROUP BY 1
        )
        SELECT
          COALESCE(a.workspace, c.workspace) AS workspace,
          COALESCE(a.active_metric_count, 0)::int AS active_metric_count,
          COALESCE(c.changed_metrics_30d, 0)::int AS changed_metrics_30d,
          COALESCE(c.revision_events_30d, 0)::int AS revision_events_30d,
          ROUND((COALESCE(c.changed_metrics_30d, 0)::numeric / NULLIF(COALESCE(a.active_metric_count, 0), 0)) * 100, 2) AS churn_rate_pct,
          ROUND((COALESCE(c.revision_events_30d, 0)::numeric / NULLIF(COALESCE(c.changed_metrics_30d, 0), 0)), 2) AS avg_revisions_per_changed_metric,
          CASE
            WHEN ROUND((COALESCE(c.changed_metrics_30d, 0)::numeric / NULLIF(COALESCE(a.active_metric_count, 0), 0)) * 100, 2) > 20 THEN 'red'
            WHEN ROUND((COALESCE(c.changed_metrics_30d, 0)::numeric / NULLIF(COALESCE(a.active_metric_count, 0), 0)) * 100, 2) >= 10 THEN 'amber'
            ELSE 'green'
          END AS churn_status
        FROM active_metrics a
        FULL OUTER JOIN changed c ON c.workspace = a.workspace;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_es_standardized_monitor_pct AS
        SELECT
          COALESCE(m.workspace_name, m.workspace_id) AS workspace,
          COUNT(*)::int AS total_metrics,
          SUM({metric_template_present_expr})::int AS standardized_metrics,
          ROUND((SUM({metric_template_present_expr})::numeric / NULLIF(COUNT(*), 0)) * 100, 2) AS standardized_monitor_pct,
          CASE
            WHEN ROUND((SUM({metric_template_present_expr})::numeric / NULLIF(COUNT(*), 0)) * 100, 2) >= 80 THEN 'green'
            WHEN ROUND((SUM({metric_template_present_expr})::numeric / NULLIF(COUNT(*), 0)) * 100, 2) >= 60 THEN 'amber'
            ELSE 'red'
          END AS standardization_status
        FROM bigeye.dim_metric m
        WHERE m.metric_deleted_at IS NULL
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_es_stale_monitor_pct AS
        SELECT
          workspace,
          COUNT(*)::int AS total_metrics,
          SUM(CASE WHEN staleness_bucket IN ('never_run', 'stale_30d_plus', 'stale_7d_30d') THEN 1 ELSE 0 END)::int AS stale_metrics,
          ROUND(
            (
              SUM(CASE WHEN staleness_bucket IN ('never_run', 'stale_30d_plus', 'stale_7d_30d') THEN 1 ELSE 0 END)::numeric
              / NULLIF(COUNT(*), 0)
            ) * 100,
            2
          ) AS stale_monitor_pct,
          CASE
            WHEN ROUND(
              (
                SUM(CASE WHEN staleness_bucket IN ('never_run', 'stale_30d_plus', 'stale_7d_30d') THEN 1 ELSE 0 END)::numeric
                / NULLIF(COUNT(*), 0)
              ) * 100,
              2
            ) > 12 THEN 'red'
            WHEN ROUND(
              (
                SUM(CASE WHEN staleness_bucket IN ('never_run', 'stale_30d_plus', 'stale_7d_30d') THEN 1 ELSE 0 END)::numeric
                / NULLIF(COUNT(*), 0)
              ) * 100,
              2
            ) >= 5 THEN 'amber'
            ELSE 'green'
          END AS staleness_status
        FROM analytics.bigeye_engineering_metric_staleness
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_es_failure_by_metric_category_30d AS
        WITH category_runs AS (
          SELECT
            COALESCE(m.workspace_name, m.workspace_id) AS workspace,
            COALESCE(NULLIF(TRIM(COALESCE(m.new_metric_category, m.metric_category, m.metric_type, '')), ''), 'unknown') AS metric_category,
            COUNT(*)::int AS total_runs,
            SUM(CASE WHEN LOWER(COALESCE(f.metric_run_status, '')) IN ('failed', 'error') THEN 1 ELSE 0 END)::int AS failed_runs
          FROM bigeye.fact_metric_run f
          LEFT JOIN bigeye.dim_metric m ON m.metric_id = f.metric_id
          WHERE COALESCE(f.metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
          GROUP BY 1, 2
        )
        SELECT
          workspace,
          metric_category,
          total_runs,
          failed_runs,
          ROUND((failed_runs::numeric / NULLIF(total_runs, 0)) * 100, 2) AS failure_rate_pct,
          CASE
            WHEN ROUND((failed_runs::numeric / NULLIF(total_runs, 0)) * 100, 2) > 15 THEN 'red'
            WHEN ROUND((failed_runs::numeric / NULLIF(total_runs, 0)) * 100, 2) >= 8 THEN 'amber'
            ELSE 'green'
          END AS failure_status
        FROM category_runs
        WHERE total_runs > 0;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_it_director_scorecard AS
        SELECT
          t.workspace,
          t.trusted_coverage_score,
          t.trusted_coverage_status,
          r.enterprise_risk_index,
          r.risk_status,
          g.governance_drift_rate_pct,
          g.drift_status
        FROM analytics.bigeye_v2_it_trusted_coverage_score t
        LEFT JOIN analytics.bigeye_v2_it_enterprise_risk_index r ON r.workspace = t.workspace
        LEFT JOIN analytics.bigeye_v2_it_governance_drift_rate_30d g ON g.workspace = t.workspace;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_it_director_narrative AS
        SELECT
          workspace,
          'Trusted coverage score is ' || COALESCE(trusted_coverage_score::text, '0')
          || ' with ' || COALESCE(enterprise_risk_index::text, '0')
          || ' risk index and governance drift at ' || COALESCE(governance_drift_rate_pct::text, '0')
          || ' percent.' AS narrative_summary
        FROM analytics.bigeye_v2_it_director_scorecard;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_project_manager_scorecard AS
        WITH ack AS (
          SELECT
            ROUND(AVG(ack_breach_pct), 2) AS avg_ack_breach_pct
          FROM analytics.bigeye_v2_pm_issue_ack_breach_pct_7d
        ),
        backlog AS (
          SELECT
            MAX(net_backlog_delta_rolling_30d)::int AS net_backlog_delta_rolling_30d
          FROM analytics.bigeye_v2_pm_backlog_flow_30d
        ),
        impact AS (
          SELECT
            workspace,
            COUNT(*)::int AS open_high_impact_items,
            MAX(weighted_backlog_score)::numeric(12,2) AS top_weighted_backlog_score
          FROM analytics.bigeye_v2_pm_incident_impact_backlog
          WHERE impact_status IN ('amber', 'red')
          GROUP BY 1
        )
        SELECT
          c.workspace,
          c.close_breach_pct,
          c.close_sla_status,
          a.avg_ack_breach_pct,
          b.net_backlog_delta_rolling_30d,
          COALESCE(i.open_high_impact_items, 0)::int AS open_high_impact_items,
          COALESCE(i.top_weighted_backlog_score, 0)::numeric(12,2) AS top_weighted_backlog_score
        FROM analytics.bigeye_v2_pm_issue_close_breach_pct_30d c
        CROSS JOIN ack a
        CROSS JOIN backlog b
        LEFT JOIN impact i ON i.workspace = c.workspace;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_project_manager_narrative AS
        SELECT
          workspace,
          'Close breach is ' || COALESCE(close_breach_pct::text, '0')
          || ' percent, ack breach is ' || COALESCE(avg_ack_breach_pct::text, '0')
          || ' percent, and high-impact open items total ' || COALESCE(open_high_impact_items::text, '0')
          || '.' AS narrative_summary
        FROM analytics.bigeye_v2_project_manager_scorecard;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_engineering_senior_scorecard AS
        SELECT
          COALESCE(c.workspace, s.workspace, st.workspace) AS workspace,
          c.churn_rate_pct,
          c.churn_status,
          s.standardized_monitor_pct,
          s.standardization_status,
          st.stale_monitor_pct,
          st.staleness_status
        FROM analytics.bigeye_v2_es_monitor_change_churn_30d c
        FULL OUTER JOIN analytics.bigeye_v2_es_standardized_monitor_pct s ON s.workspace = c.workspace
        FULL OUTER JOIN analytics.bigeye_v2_es_stale_monitor_pct st ON st.workspace = COALESCE(c.workspace, s.workspace);

        CREATE OR REPLACE VIEW analytics.bigeye_v2_engineering_senior_narrative AS
        SELECT
          workspace,
          'Monitor churn is ' || COALESCE(churn_rate_pct::text, '0')
          || ' percent, standardization is ' || COALESCE(standardized_monitor_pct::text, '0')
          || ' percent, and stale monitors are ' || COALESCE(stale_monitor_pct::text, '0')
          || ' percent.' AS narrative_summary
        FROM analytics.bigeye_v2_engineering_senior_scorecard;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_sa_pipeline_success_rate_30d AS
        SELECT
          pipeline_name,
          SUM(total_runs)::int AS total_runs_30d,
          SUM(successful_runs)::int AS successful_runs_30d,
          SUM(non_successful_runs)::int AS non_successful_runs_30d,
          ROUND((SUM(successful_runs)::numeric / NULLIF(SUM(total_runs), 0)) * 100, 2) AS pipeline_success_rate_pct,
          CASE
            WHEN ROUND((SUM(successful_runs)::numeric / NULLIF(SUM(total_runs), 0)) * 100, 2) < 97 THEN 'red'
            WHEN ROUND((SUM(successful_runs)::numeric / NULLIF(SUM(total_runs), 0)) * 100, 2) < 99 THEN 'amber'
            ELSE 'green'
          END AS success_status
        FROM analytics.bigeye_sa_pipeline_success_rate_30d
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_sa_pipeline_failure_burst_count_7d AS
        WITH base AS (
          SELECT
            date_trunc('day', started_at)::date AS run_day,
            pipeline_name,
            SUM(CASE WHEN LOWER(COALESCE(status, 'unknown')) NOT IN ('success', 'succeeded', 'completed') THEN 1 ELSE 0 END)::int AS failed_runs
          FROM analytics.pipeline_runs
          WHERE pipeline_name LIKE 'bigeye%'
            AND started_at >= NOW() - INTERVAL '7 days'
          GROUP BY 1, 2
        )
        SELECT
          pipeline_name,
          COUNT(*) FILTER (WHERE failed_runs >= 2)::int AS failure_burst_count_7d,
          MAX(failed_runs)::int AS max_failed_runs_in_day,
          SUM(failed_runs)::int AS total_failed_runs_7d,
          CASE
            WHEN COUNT(*) FILTER (WHERE failed_runs >= 2) >= 2 THEN 'red'
            WHEN COUNT(*) FILTER (WHERE failed_runs >= 2) = 1 THEN 'amber'
            ELSE 'green'
          END AS burst_status
        FROM base
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_sa_operational_exception_queue AS
        WITH freshness AS (
          SELECT
            'freshness'::text AS exception_type,
            object_name AS exception_key,
            NULL::text AS workspace,
            object_name AS subject_name,
            ROUND(EXTRACT(EPOCH FROM (NOW() - latest_loaded_at)) / 3600.0, 2) AS severity_score,
            'hours_since_load=' || ROUND(EXTRACT(EPOCH FROM (NOW() - latest_loaded_at)) / 3600.0, 2)::text AS evidence,
            CASE
              WHEN latest_loaded_at IS NULL OR NOW() - latest_loaded_at > INTERVAL '24 hours' THEN 'red'
              WHEN NOW() - latest_loaded_at > INTERVAL '12 hours' THEN 'amber'
              ELSE 'green'
            END AS status
          FROM analytics.bigeye_data_freshness
        ),
        bursts AS (
          SELECT
            'pipeline_burst'::text AS exception_type,
            pipeline_name AS exception_key,
            NULL::text AS workspace,
            pipeline_name AS subject_name,
            (failure_burst_count_7d * 25 + total_failed_runs_7d)::numeric(12,2) AS severity_score,
            'burst_count=' || failure_burst_count_7d::text || ', failed_runs=' || total_failed_runs_7d::text AS evidence,
            burst_status AS status
          FROM analytics.bigeye_v2_sa_pipeline_failure_burst_count_7d
        ),
        repeat_failures AS (
          SELECT
            'repeat_failure'::text AS exception_type,
            metric_id AS exception_key,
            workspace,
            metric_name AS subject_name,
            (failed_runs_30d * 4 + failed_days_30d * 2)::numeric(12,2) AS severity_score,
            'reason=' || metric_run_failure_reason || ', failed_runs=' || failed_runs_30d::text AS evidence,
            CASE
              WHEN failed_runs_30d >= 10 THEN 'red'
              WHEN failed_runs_30d >= 5 THEN 'amber'
              ELSE 'green'
            END AS status
          FROM analytics.bigeye_se_monitor_repeat_failure_30d
          WHERE is_repeat_failure
        )
        SELECT *
        FROM (
          SELECT * FROM freshness
          UNION ALL
          SELECT * FROM bursts
          UNION ALL
          SELECT * FROM repeat_failures
        ) q
        WHERE status IN ('amber', 'red')
        ORDER BY severity_score DESC NULLS LAST, exception_type, subject_name;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_system_admin_scorecard AS
        WITH pipeline AS (
          SELECT
            ROUND(AVG(pipeline_success_rate_pct), 2) AS avg_pipeline_success_rate_pct,
            SUM(non_successful_runs_30d)::int AS total_non_successful_runs_30d
          FROM analytics.bigeye_v2_sa_pipeline_success_rate_30d
        ),
        bursts AS (
          SELECT
            SUM(failure_burst_count_7d)::int AS failure_burst_count_7d
          FROM analytics.bigeye_v2_sa_pipeline_failure_burst_count_7d
        ),
        queue AS (
          SELECT
            COUNT(*)::int AS exception_queue_size,
            MAX(severity_score)::numeric(12,2) AS top_exception_severity
          FROM analytics.bigeye_v2_sa_operational_exception_queue
        )
        SELECT
          avg_pipeline_success_rate_pct,
          total_non_successful_runs_30d,
          failure_burst_count_7d,
          exception_queue_size,
          COALESCE(top_exception_severity, 0)::numeric(12,2) AS top_exception_severity
        FROM pipeline, bursts, queue;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_system_admin_narrative AS
        SELECT
          'Average pipeline success is ' || COALESCE(avg_pipeline_success_rate_pct::text, '0')
          || ' percent with ' || COALESCE(failure_burst_count_7d::text, '0')
          || ' burst events and an exception queue of ' || COALESCE(exception_queue_size::text, '0')
          || ' items.' AS narrative_summary
        FROM analytics.bigeye_v2_system_admin_scorecard;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_se_linked_column_coverage_pct AS
        WITH {linked_columns_coverage_cte}
        SELECT
          workspace,
          total_metrics,
          linked_metrics,
          ROUND((linked_metrics::numeric / NULLIF(total_metrics, 0)) * 100, 2) AS linked_column_coverage_pct,
          CASE
            WHEN ROUND((linked_metrics::numeric / NULLIF(total_metrics, 0)) * 100, 2) < 70 THEN 'red'
            WHEN ROUND((linked_metrics::numeric / NULLIF(total_metrics, 0)) * 100, 2) < 85 THEN 'amber'
            ELSE 'green'
          END AS linkage_status
        FROM linked_metrics;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_se_monitor_repeat_failure_count_30d AS
        SELECT
          workspace,
          dataset,
          metric_id,
          metric_name,
          metric_run_failure_reason,
          failed_runs_30d,
          failed_days_30d,
          is_repeat_failure,
          last_failed_at,
          CASE
            WHEN failed_runs_30d >= 10 THEN 'red'
            WHEN failed_runs_30d >= 5 THEN 'amber'
            ELSE 'green'
          END AS repeat_failure_status
        FROM analytics.bigeye_se_monitor_repeat_failure_30d;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_se_template_usage_by_metric_type AS
        SELECT
          COALESCE(workspace_name, workspace_id) AS workspace,
          COALESCE(NULLIF(TRIM(COALESCE(metric_type, new_metric_category, metric_category, '')), ''), 'unknown') AS metric_type,
          COUNT(*)::int AS total_metrics,
          SUM({metric_template_present_expr})::int AS templated_metrics,
          ROUND((SUM({metric_template_present_expr})::numeric / NULLIF(COUNT(*), 0)) * 100, 2) AS template_usage_pct,
          CASE
            WHEN ROUND((SUM({metric_template_present_expr})::numeric / NULLIF(COUNT(*), 0)) * 100, 2) < 50 THEN 'red'
            WHEN ROUND((SUM({metric_template_present_expr})::numeric / NULLIF(COUNT(*), 0)) * 100, 2) < 75 THEN 'amber'
            ELSE 'green'
          END AS template_status
        FROM bigeye.dim_metric m
        WHERE m.metric_deleted_at IS NULL
        GROUP BY 1, 2;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_se_threshold_configuration_mix AS
        SELECT
          COALESCE(workspace_name, workspace_id) AS workspace,
          COALESCE(NULLIF(TRIM(COALESCE(metric_type, new_metric_category, metric_category, '')), ''), 'unknown') AS metric_type,
          COALESCE(NULLIF(TRIM(COALESCE(threshold_type, '')), ''), 'unknown') AS threshold_type,
          COALESCE(NULLIF(TRIM(COALESCE(threshold_bound, '')), ''), 'unknown') AS threshold_bound,
          COALESCE(NULLIF(TRIM(COALESCE(threshold_sensitivity, '')), ''), 'unknown') AS threshold_sensitivity,
          COUNT(*)::int AS metric_count,
          CASE
            WHEN COALESCE(NULLIF(TRIM(COALESCE(threshold_type, '')), ''), 'unknown') IN ('unknown', 'none') THEN 'red'
            WHEN COALESCE(NULLIF(TRIM(COALESCE(threshold_sensitivity, '')), ''), 'unknown') IN ('unknown', 'default') THEN 'amber'
            ELSE 'green'
          END AS threshold_pattern_status
        FROM bigeye.dim_metric
        WHERE metric_deleted_at IS NULL
        GROUP BY 1, 2, 3, 4, 5;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_se_profiled_unmonitored_field_count AS
        WITH {profiled_unmonitored_cte}
        SELECT
          p.workspace,
          p.dataset,
          COUNT(*)::int AS profiled_field_count,
          COUNT(*) FILTER (
            WHERE NOT EXISTS (
              SELECT 1
              FROM monitor_fields m
              WHERE m.workspace = p.workspace
                AND m.dataset_id = p.dataset_id
                AND m.monitored_field_name = p.dataset_field_name
            )
          )::int AS unmonitored_field_count,
          ROUND(
            (
              COUNT(*) FILTER (
                WHERE NOT EXISTS (
                  SELECT 1
                  FROM monitor_fields m
                  WHERE m.workspace = p.workspace
                    AND m.dataset_id = p.dataset_id
                    AND m.monitored_field_name = p.dataset_field_name
                )
              )::numeric / NULLIF(COUNT(*), 0)
            ) * 100,
            2
          ) AS unmonitored_field_pct,
          CASE
            WHEN ROUND(
              (
                COUNT(*) FILTER (
                  WHERE NOT EXISTS (
                    SELECT 1
                    FROM monitor_fields m
                    WHERE m.workspace = p.workspace
                      AND m.dataset_id = p.dataset_id
                      AND m.monitored_field_name = p.dataset_field_name
                  )
                )::numeric / NULLIF(COUNT(*), 0)
              ) * 100,
              2
            ) >= 40 THEN 'red'
            WHEN ROUND(
              (
                COUNT(*) FILTER (
                  WHERE NOT EXISTS (
                    SELECT 1
                    FROM monitor_fields m
                    WHERE m.workspace = p.workspace
                      AND m.dataset_id = p.dataset_id
                      AND m.monitored_field_name = p.dataset_field_name
                  )
                )::numeric / NULLIF(COUNT(*), 0)
              ) * 100,
              2
            ) >= 20 THEN 'amber'
            ELSE 'green'
          END AS opportunity_status
        FROM profiled_fields p
        GROUP BY 1, 2;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_system_engineer_scorecard AS
        WITH linkage AS (
          SELECT ROUND(AVG(linked_column_coverage_pct), 2) AS avg_linked_column_coverage_pct
          FROM analytics.bigeye_v2_se_linked_column_coverage_pct
        ),
        repeat_failures AS (
          SELECT COUNT(*)::int AS repeat_failure_pool
          FROM analytics.bigeye_v2_se_monitor_repeat_failure_count_30d
          WHERE is_repeat_failure
        ),
        template AS (
          SELECT ROUND(AVG(template_usage_pct), 2) AS avg_template_usage_pct
          FROM analytics.bigeye_v2_se_template_usage_by_metric_type
        ),
        opportunity AS (
          SELECT SUM(unmonitored_field_count)::int AS total_unmonitored_fields
          FROM analytics.bigeye_v2_se_profiled_unmonitored_field_count
        )
        SELECT
          avg_linked_column_coverage_pct,
          repeat_failure_pool,
          avg_template_usage_pct,
          total_unmonitored_fields
        FROM linkage, repeat_failures, template, opportunity;

        CREATE OR REPLACE VIEW analytics.bigeye_v2_system_engineer_narrative AS
        SELECT
          'Linked column coverage averages ' || COALESCE(avg_linked_column_coverage_pct::text, '0')
          || ' percent, repeat failure pool is ' || COALESCE(repeat_failure_pool::text, '0')
          || ', template usage averages ' || COALESCE(avg_template_usage_pct::text, '0')
          || ' percent, and unmonitored profiled fields total ' || COALESCE(total_unmonitored_fields::text, '0')
          || '.' AS narrative_summary
        FROM analytics.bigeye_v2_system_engineer_scorecard;

        CREATE OR REPLACE VIEW analytics.bigeye_value_realization_monthly AS
        WITH coverage AS (
          SELECT
            metric_run_month_date AS value_month,
            cnt_metric_runs,
            cntd_billable_metric_runs,
            cntd_datasets,
            cntd_billable_datasets,
            billable_run_coverage_pct,
            billable_dataset_coverage_pct
          FROM analytics.bigeye_management_coverage_trend_monthly
        ),
        issue_monthly AS (
          SELECT
            date_trunc('month', COALESCE(issue_created_at::timestamptz, NOW()))::date AS value_month,
            COUNT(*)::int AS issues_created,
            SUM(
              CASE
                WHEN {issue_acked_at_expr} IS NOT NULL
                  AND {issue_acked_at_expr} <= COALESCE(issue_created_at::timestamptz, NOW()) + INTERVAL '24 hours'
                THEN 1
                ELSE 0
              END
            )::int AS issues_acked_within_sla,
            SUM(
              CASE
                WHEN issue_closed_at IS NOT NULL
                  AND issue_closed_at::timestamptz <= COALESCE(issue_created_at::timestamptz, NOW()) + INTERVAL '7 days'
                THEN 1
                ELSE 0
              END
            )::int AS issues_closed_within_sla
          FROM bigeye.dim_issue
          GROUP BY 1
        ),
        run_quality AS (
          SELECT
            date_trunc('month', COALESCE(metric_run_at::timestamptz, NOW()))::date AS value_month,
            COUNT(*)::int AS total_runs,
            SUM(CASE WHEN LOWER(COALESCE(metric_run_status, '')) IN ('passed', 'success') THEN 1 ELSE 0 END)::int AS successful_runs,
            SUM(CASE WHEN LOWER(COALESCE(metric_run_status, '')) IN ('failed', 'error') THEN 1 ELSE 0 END)::int AS failed_runs
          FROM bigeye.fact_metric_run
          GROUP BY 1
        ),
        base AS (
          SELECT
            c.value_month,
            c.cnt_metric_runs,
            c.cntd_billable_metric_runs,
            c.cntd_datasets,
            c.cntd_billable_datasets,
            c.billable_run_coverage_pct,
            c.billable_dataset_coverage_pct,
            COALESCE(i.issues_created, 0)::int AS issues_created,
            COALESCE(i.issues_acked_within_sla, 0)::int AS issues_acked_within_sla,
            COALESCE(i.issues_closed_within_sla, 0)::int AS issues_closed_within_sla,
            CASE
              WHEN COALESCE(i.issues_created, 0) = 0 THEN 100::numeric
              ELSE ROUND((i.issues_acked_within_sla::numeric / NULLIF(i.issues_created, 0)) * 100, 2)
            END AS ack_within_sla_pct,
            CASE
              WHEN COALESCE(i.issues_created, 0) = 0 THEN 100::numeric
              ELSE ROUND((i.issues_closed_within_sla::numeric / NULLIF(i.issues_created, 0)) * 100, 2)
            END AS close_within_sla_pct,
            COALESCE(r.total_runs, 0)::int AS total_runs,
            COALESCE(r.successful_runs, 0)::int AS successful_runs,
            COALESCE(r.failed_runs, 0)::int AS failed_runs,
            CASE
              WHEN COALESCE(r.total_runs, 0) = 0 THEN 100::numeric
              ELSE ROUND((r.successful_runs::numeric / NULLIF(r.total_runs, 0)) * 100, 2)
            END AS run_success_rate_pct
          FROM coverage c
          LEFT JOIN issue_monthly i ON i.value_month = c.value_month
          LEFT JOIN run_quality r ON r.value_month = c.value_month
        )
        SELECT
          value_month,
          cnt_metric_runs,
          cntd_billable_metric_runs,
          cntd_datasets,
          cntd_billable_datasets,
          billable_run_coverage_pct,
          billable_dataset_coverage_pct,
          issues_created,
          issues_acked_within_sla,
          issues_closed_within_sla,
          ack_within_sla_pct,
          close_within_sla_pct,
          total_runs,
          successful_runs,
          failed_runs,
          run_success_rate_pct,
          ROUND(cnt_metric_runs::numeric * 0.03, 2) AS estimated_manual_review_hours_saved,
          ROUND((issues_acked_within_sla::numeric * 0.50) + (issues_closed_within_sla::numeric * 1.50), 2) AS estimated_response_hours_saved,
          ROUND(
            ((cnt_metric_runs::numeric * 0.03) + (issues_acked_within_sla::numeric * 0.50) + (issues_closed_within_sla::numeric * 1.50)) * 95,
            2
          ) AS estimated_value_usd,
          ROUND(
            (billable_dataset_coverage_pct * 0.35)
            + (billable_run_coverage_pct * 0.25)
            + (ack_within_sla_pct * 0.20)
            + (close_within_sla_pct * 0.10)
            + (run_success_rate_pct * 0.10),
            2
          ) AS value_realization_index
        FROM base;

        CREATE OR REPLACE VIEW analytics.bigeye_value_driver_breakdown_current AS
        WITH latest AS (
          SELECT *
          FROM analytics.bigeye_value_realization_monthly
          ORDER BY value_month DESC
          LIMIT 1
        )
        SELECT
          value_month,
          'billable_dataset_coverage_pct' AS driver_name,
          'Billable dataset coverage' AS driver_label,
          0.35::numeric(6,2) AS driver_weight,
          billable_dataset_coverage_pct AS driver_value_pct,
          ROUND(billable_dataset_coverage_pct * 0.35, 2) AS weighted_contribution,
          CASE
            WHEN billable_dataset_coverage_pct >= 85 THEN 'green'
            WHEN billable_dataset_coverage_pct >= 70 THEN 'amber'
            ELSE 'red'
          END AS driver_status
        FROM latest
        UNION ALL
        SELECT
          value_month,
          'billable_run_coverage_pct' AS driver_name,
          'Billable run coverage' AS driver_label,
          0.25::numeric(6,2) AS driver_weight,
          billable_run_coverage_pct AS driver_value_pct,
          ROUND(billable_run_coverage_pct * 0.25, 2) AS weighted_contribution,
          CASE
            WHEN billable_run_coverage_pct >= 85 THEN 'green'
            WHEN billable_run_coverage_pct >= 70 THEN 'amber'
            ELSE 'red'
          END AS driver_status
        FROM latest
        UNION ALL
        SELECT
          value_month,
          'ack_within_sla_pct' AS driver_name,
          'Ack discipline' AS driver_label,
          0.20::numeric(6,2) AS driver_weight,
          ack_within_sla_pct AS driver_value_pct,
          ROUND(ack_within_sla_pct * 0.20, 2) AS weighted_contribution,
          CASE
            WHEN ack_within_sla_pct >= 90 THEN 'green'
            WHEN ack_within_sla_pct >= 75 THEN 'amber'
            ELSE 'red'
          END AS driver_status
        FROM latest
        UNION ALL
        SELECT
          value_month,
          'close_within_sla_pct' AS driver_name,
          'Close discipline' AS driver_label,
          0.10::numeric(6,2) AS driver_weight,
          close_within_sla_pct AS driver_value_pct,
          ROUND(close_within_sla_pct * 0.10, 2) AS weighted_contribution,
          CASE
            WHEN close_within_sla_pct >= 85 THEN 'green'
            WHEN close_within_sla_pct >= 70 THEN 'amber'
            ELSE 'red'
          END AS driver_status
        FROM latest
        UNION ALL
        SELECT
          value_month,
          'run_success_rate_pct' AS driver_name,
          'Metric run success' AS driver_label,
          0.10::numeric(6,2) AS driver_weight,
          run_success_rate_pct AS driver_value_pct,
          ROUND(run_success_rate_pct * 0.10, 2) AS weighted_contribution,
          CASE
            WHEN run_success_rate_pct >= 98 THEN 'green'
            WHEN run_success_rate_pct >= 94 THEN 'amber'
            ELSE 'red'
          END AS driver_status
        FROM latest;

        CREATE OR REPLACE VIEW analytics.bigeye_value_billable_asset_rank_current AS
        WITH latest_month AS (
          SELECT MAX(metric_run_month) AS metric_run_month
          FROM analytics.bigeye_management_billable_dataset_rank
        ),
        billable AS (
          SELECT
            dataset,
            SUM(metric_runs)::int AS metric_runs,
            SUM(rows_scanned)::bigint AS rows_scanned,
            SUM(rows_matched)::bigint AS rows_matched
          FROM analytics.bigeye_management_billable_dataset_rank
          WHERE metric_run_month = (SELECT metric_run_month FROM latest_month)
          GROUP BY 1
        ),
        issue_pressure AS (
          SELECT
            COALESCE(m.dataset_name, m.dataset_id, '(unknown)') AS dataset,
            COUNT(*) FILTER (
              WHERE LOWER(COALESCE(i.issue_current_status, '')) NOT IN ('closed', 'resolved')
            )::int AS open_issue_count,
            SUM(CASE WHEN {issue_incident_expr} THEN 1 ELSE 0 END)::int AS incident_count,
            ROUND(AVG({issue_priority_expr}), 2) AS avg_priority_score
          FROM bigeye.dim_issue i
          LEFT JOIN bigeye.dim_metric m ON m.metric_id = i.metric_id
          GROUP BY 1
        ),
        failure AS (
          SELECT
            dataset,
            ROUND(AVG(failure_rate_pct), 2) AS failure_rate_pct
          FROM analytics.bigeye_engineering_dataset_failure
          GROUP BY 1
        )
        SELECT
          b.dataset,
          b.metric_runs,
          b.rows_scanned,
          b.rows_matched,
          COALESCE(ip.open_issue_count, 0)::int AS open_issue_count,
          COALESCE(ip.incident_count, 0)::int AS incident_count,
          COALESCE(ip.avg_priority_score, 1)::numeric(12,2) AS avg_priority_score,
          COALESCE(f.failure_rate_pct, 0)::numeric(12,2) AS failure_rate_pct,
          ROUND(
            LEAST(b.metric_runs::numeric / 25.0, 40)
            + (LEAST(COALESCE(f.failure_rate_pct, 0), 100) * 0.60)
            + (LEAST(COALESCE(ip.open_issue_count, 0), 15) * 2.50)
            + (LEAST(COALESCE(ip.incident_count, 0), 10) * 3.00)
            + (LEAST(COALESCE(ip.avg_priority_score, 1), 5) * 2.00)
            + (LEAST(COALESCE(b.rows_scanned, 0)::numeric / 1000000, 20) * 0.50),
            2
          ) AS billable_attention_score,
          CASE
            WHEN (
              LEAST(b.metric_runs::numeric / 25.0, 40)
              + (LEAST(COALESCE(f.failure_rate_pct, 0), 100) * 0.60)
              + (LEAST(COALESCE(ip.open_issue_count, 0), 15) * 2.50)
              + (LEAST(COALESCE(ip.incident_count, 0), 10) * 3.00)
              + (LEAST(COALESCE(ip.avg_priority_score, 1), 5) * 2.00)
              + (LEAST(COALESCE(b.rows_scanned, 0)::numeric / 1000000, 20) * 0.50)
            ) >= 70 THEN 'red'
            WHEN (
              LEAST(b.metric_runs::numeric / 25.0, 40)
              + (LEAST(COALESCE(f.failure_rate_pct, 0), 100) * 0.60)
              + (LEAST(COALESCE(ip.open_issue_count, 0), 15) * 2.50)
              + (LEAST(COALESCE(ip.incident_count, 0), 10) * 3.00)
              + (LEAST(COALESCE(ip.avg_priority_score, 1), 5) * 2.00)
              + (LEAST(COALESCE(b.rows_scanned, 0)::numeric / 1000000, 20) * 0.50)
            ) >= 45 THEN 'amber'
            ELSE 'green'
          END AS attention_status
        FROM billable b
        LEFT JOIN issue_pressure ip ON ip.dataset = b.dataset
        LEFT JOIN failure f ON f.dataset = b.dataset;

        CREATE OR REPLACE VIEW analytics.bigeye_value_roi_scorecard AS
        WITH latest AS (
          SELECT *
          FROM analytics.bigeye_value_realization_monthly
          ORDER BY value_month DESC
          LIMIT 1
        ),
        asset_pressure AS (
          SELECT
            COUNT(*) FILTER (WHERE attention_status = 'red')::int AS high_attention_assets,
            COUNT(*) FILTER (WHERE attention_status = 'amber')::int AS amber_attention_assets
          FROM analytics.bigeye_value_billable_asset_rank_current
        ),
        weakest_driver AS (
          SELECT driver_label
          FROM analytics.bigeye_value_driver_breakdown_current
          ORDER BY driver_value_pct ASC, driver_weight DESC
          LIMIT 1
        )
        SELECT
          l.value_month,
          l.value_realization_index,
          l.estimated_value_usd,
          ROUND(l.estimated_manual_review_hours_saved + l.estimated_response_hours_saved, 2) AS estimated_total_hours_saved,
          l.billable_dataset_coverage_pct,
          l.billable_run_coverage_pct,
          l.ack_within_sla_pct,
          l.close_within_sla_pct,
          l.run_success_rate_pct,
          COALESCE(a.high_attention_assets, 0)::int AS high_attention_assets,
          COALESCE(a.amber_attention_assets, 0)::int AS amber_attention_assets,
          COALESCE(w.driver_label, 'n/a') AS primary_constraint
        FROM latest l
        CROSS JOIN asset_pressure a
        CROSS JOIN weakest_driver w;

        CREATE OR REPLACE VIEW analytics.bigeye_stability_daily_control_tower_30d AS
        WITH date_spine AS (
          SELECT generate_series(CURRENT_DATE - 29, CURRENT_DATE, INTERVAL '1 day')::date AS control_day
        ),
        run_daily AS (
          SELECT
            date_trunc('day', COALESCE(metric_run_at::timestamptz, NOW()))::date AS control_day,
            COUNT(*)::int AS total_runs,
            SUM(CASE WHEN LOWER(COALESCE(metric_run_status, '')) IN ('passed', 'success') THEN 1 ELSE 0 END)::int AS successful_runs,
            SUM(CASE WHEN LOWER(COALESCE(metric_run_status, '')) IN ('failed', 'error') THEN 1 ELSE 0 END)::int AS failed_runs
          FROM bigeye.fact_metric_run
          WHERE COALESCE(metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
          GROUP BY 1
        ),
        issue_daily AS (
          SELECT
            date_trunc('day', COALESCE(issue_created_at::timestamptz, NOW()))::date AS control_day,
            COUNT(*)::int AS issues_created,
            SUM(
              CASE
                WHEN issue_closed_at IS NOT NULL THEN 1
                ELSE 0
              END
            )::int AS issues_closed,
            SUM(
              CASE
                WHEN {issue_acked_at_expr} IS NULL
                  OR {issue_acked_at_expr} > COALESCE(issue_created_at::timestamptz, NOW()) + INTERVAL '24 hours'
                THEN 1
                ELSE 0
              END
            )::int AS ack_breach_issues
          FROM bigeye.dim_issue
          WHERE COALESCE(issue_created_at::timestamptz, NOW()) >= NOW() - INTERVAL '30 days'
          GROUP BY 1
        ),
        open_backlog AS (
          SELECT
            d.control_day,
            COUNT(i.issue_id)::int AS open_issue_backlog
          FROM date_spine d
          LEFT JOIN bigeye.dim_issue i
            ON COALESCE(i.issue_created_at::timestamptz, NOW())::date <= d.control_day
           AND (
             i.issue_closed_at IS NULL
             OR i.issue_closed_at::timestamptz::date > d.control_day
           )
          GROUP BY 1
        ),
        failed_metric_days AS (
          SELECT
            metric_id,
            date_trunc('day', COALESCE(metric_run_at::timestamptz, NOW()))::date AS fail_day
          FROM bigeye.fact_metric_run
          WHERE COALESCE(metric_run_at::timestamptz, NOW()) >= NOW() - INTERVAL '36 days'
            AND LOWER(COALESCE(metric_run_status, '')) IN ('failed', 'error')
          GROUP BY 1, 2
        ),
        repeat_failures AS (
          SELECT
            d.control_day,
            COUNT(*)::int AS repeat_failure_metrics_7d
          FROM date_spine d
          JOIN (
            SELECT
              d2.control_day,
              f.metric_id
            FROM date_spine d2
            JOIN failed_metric_days f
              ON f.fail_day BETWEEN d2.control_day - 6 AND d2.control_day
            GROUP BY 1, 2
            HAVING COUNT(*) >= 2
          ) repeated
            ON repeated.control_day = d.control_day
          GROUP BY 1
        )
        SELECT
          d.control_day,
          COALESCE(r.total_runs, 0)::int AS total_runs,
          COALESCE(r.successful_runs, 0)::int AS successful_runs,
          COALESCE(r.failed_runs, 0)::int AS failed_runs,
          CASE
            WHEN COALESCE(r.total_runs, 0) = 0 THEN 100::numeric
            ELSE ROUND((r.successful_runs::numeric / NULLIF(r.total_runs, 0)) * 100, 2)
          END AS run_success_rate_pct,
          COALESCE(i.issues_created, 0)::int AS issues_created,
          COALESCE(i.issues_closed, 0)::int AS issues_closed,
          CASE
            WHEN COALESCE(i.issues_created, 0) = 0 THEN 0::numeric
            ELSE ROUND((i.ack_breach_issues::numeric / NULLIF(i.issues_created, 0)) * 100, 2)
          END AS ack_breach_pct,
          COALESCE(o.open_issue_backlog, 0)::int AS open_issue_backlog,
          COALESCE(rf.repeat_failure_metrics_7d, 0)::int AS repeat_failure_metrics_7d,
          CASE
            WHEN
              (CASE
                WHEN COALESCE(r.total_runs, 0) = 0 THEN 100::numeric
                ELSE ROUND((r.successful_runs::numeric / NULLIF(r.total_runs, 0)) * 100, 2)
              END) < 95
              OR COALESCE(o.open_issue_backlog, 0) >= 20
              OR COALESCE(rf.repeat_failure_metrics_7d, 0) >= 10
            THEN 'red'
            WHEN
              (CASE
                WHEN COALESCE(r.total_runs, 0) = 0 THEN 100::numeric
                ELSE ROUND((r.successful_runs::numeric / NULLIF(r.total_runs, 0)) * 100, 2)
              END) < 98
              OR COALESCE(o.open_issue_backlog, 0) >= 10
              OR COALESCE(rf.repeat_failure_metrics_7d, 0) >= 5
            THEN 'amber'
            ELSE 'green'
          END AS control_status
        FROM date_spine d
        LEFT JOIN run_daily r ON r.control_day = d.control_day
        LEFT JOIN issue_daily i ON i.control_day = d.control_day
        LEFT JOIN open_backlog o ON o.control_day = d.control_day
        LEFT JOIN repeat_failures rf ON rf.control_day = d.control_day
        ORDER BY d.control_day;

        CREATE OR REPLACE VIEW analytics.bigeye_stability_pipeline_recovery_30d AS
        WITH base AS (
          SELECT
            pipeline_name,
            LOWER(COALESCE(status, 'unknown')) AS status,
            EXTRACT(EPOCH FROM (finished_at - started_at)) / 60.0 AS runtime_minutes
          FROM analytics.pipeline_runs
          WHERE pipeline_name LIKE 'bigeye%'
            AND started_at >= NOW() - INTERVAL '30 days'
        )
        SELECT
          pipeline_name,
          COUNT(*)::int AS total_runs_30d,
          SUM(CASE WHEN status IN ('success', 'succeeded', 'completed') THEN 1 ELSE 0 END)::int AS successful_runs_30d,
          SUM(CASE WHEN status NOT IN ('success', 'succeeded', 'completed') THEN 1 ELSE 0 END)::int AS non_successful_runs_30d,
          ROUND(
            (SUM(CASE WHEN status IN ('success', 'succeeded', 'completed') THEN 1 ELSE 0 END)::numeric / NULLIF(COUNT(*), 0)) * 100,
            2
          ) AS pipeline_success_rate_pct,
          ROUND(AVG(runtime_minutes), 2) AS avg_run_minutes,
          ROUND(AVG(CASE WHEN status NOT IN ('success', 'succeeded', 'completed') THEN runtime_minutes END), 2) AS avg_failure_minutes,
          ROUND((percentile_cont(0.95) WITHIN GROUP (ORDER BY runtime_minutes))::numeric, 2) AS p95_run_minutes,
          CASE
            WHEN
              ROUND(
                (SUM(CASE WHEN status IN ('success', 'succeeded', 'completed') THEN 1 ELSE 0 END)::numeric / NULLIF(COUNT(*), 0)) * 100,
                2
              ) < 90
              OR SUM(CASE WHEN status NOT IN ('success', 'succeeded', 'completed') THEN 1 ELSE 0 END) >= 3
            THEN 'red'
            WHEN
              ROUND(
                (SUM(CASE WHEN status IN ('success', 'succeeded', 'completed') THEN 1 ELSE 0 END)::numeric / NULLIF(COUNT(*), 0)) * 100,
                2
              ) < 97
              OR SUM(CASE WHEN status NOT IN ('success', 'succeeded', 'completed') THEN 1 ELSE 0 END) >= 1
            THEN 'amber'
            ELSE 'green'
          END AS recovery_status
        FROM base
        GROUP BY 1;

        CREATE OR REPLACE VIEW analytics.bigeye_stability_monitor_debt_current AS
        WITH stale AS (
          SELECT ROUND(AVG(stale_monitor_pct), 2) AS stale_monitor_pct
          FROM analytics.bigeye_v2_es_stale_monitor_pct
        ),
        repeat_failures AS (
          SELECT COUNT(*)::int AS repeat_failure_pool
          FROM analytics.bigeye_v2_se_monitor_repeat_failure_count_30d
          WHERE is_repeat_failure
        ),
        standardized AS (
          SELECT ROUND(AVG(standardized_monitor_pct), 2) AS standardized_monitor_pct
          FROM analytics.bigeye_v2_es_standardized_monitor_pct
        ),
        opportunity AS (
          SELECT
            SUM(unmonitored_field_count)::int AS total_unmonitored_fields,
            ROUND(AVG(unmonitored_field_pct), 2) AS avg_unmonitored_field_pct
          FROM analytics.bigeye_v2_se_profiled_unmonitored_field_count
        )
        SELECT
          COALESCE(s.stale_monitor_pct, 0)::numeric(12,2) AS stale_monitor_pct,
          COALESCE(r.repeat_failure_pool, 0)::int AS repeat_failure_pool,
          COALESCE(st.standardized_monitor_pct, 0)::numeric(12,2) AS standardized_monitor_pct,
          COALESCE(o.total_unmonitored_fields, 0)::int AS total_unmonitored_fields,
          COALESCE(o.avg_unmonitored_field_pct, 0)::numeric(12,2) AS avg_unmonitored_field_pct,
          ROUND(
            (LEAST(COALESCE(s.stale_monitor_pct, 0), 100) * 0.35)
            + (LEAST(COALESCE(r.repeat_failure_pool, 0) * 3.0, 100) * 0.25)
            + (LEAST(100 - COALESCE(st.standardized_monitor_pct, 0), 100) * 0.20)
            + (LEAST(COALESCE(o.avg_unmonitored_field_pct, 0), 100) * 0.20),
            2
          ) AS debt_pressure_index,
          CASE
            WHEN (
              (LEAST(COALESCE(s.stale_monitor_pct, 0), 100) * 0.35)
              + (LEAST(COALESCE(r.repeat_failure_pool, 0) * 3.0, 100) * 0.25)
              + (LEAST(100 - COALESCE(st.standardized_monitor_pct, 0), 100) * 0.20)
              + (LEAST(COALESCE(o.avg_unmonitored_field_pct, 0), 100) * 0.20)
            ) >= 60 THEN 'red'
            WHEN (
              (LEAST(COALESCE(s.stale_monitor_pct, 0), 100) * 0.35)
              + (LEAST(COALESCE(r.repeat_failure_pool, 0) * 3.0, 100) * 0.25)
              + (LEAST(100 - COALESCE(st.standardized_monitor_pct, 0), 100) * 0.20)
              + (LEAST(COALESCE(o.avg_unmonitored_field_pct, 0), 100) * 0.20)
            ) >= 35 THEN 'amber'
            ELSE 'green'
          END AS debt_status
        FROM stale s, repeat_failures r, standardized st, opportunity o;

        CREATE OR REPLACE VIEW analytics.bigeye_stability_scorecard AS
        WITH control_avg AS (
          SELECT ROUND(AVG(run_success_rate_pct), 2) AS avg_run_success_rate_pct_30d
          FROM analytics.bigeye_stability_daily_control_tower_30d
        ),
        control_latest AS (
          SELECT
            control_day,
            ack_breach_pct,
            open_issue_backlog,
            repeat_failure_metrics_7d
          FROM analytics.bigeye_stability_daily_control_tower_30d
          ORDER BY control_day DESC
          LIMIT 1
        ),
        pipeline AS (
          SELECT
            ROUND(AVG(pipeline_success_rate_pct), 2) AS avg_pipeline_success_rate_pct_30d,
            SUM(non_successful_runs_30d)::int AS total_non_successful_runs_30d,
            ROUND(AVG(avg_run_minutes), 2) AS avg_pipeline_runtime_minutes
          FROM analytics.bigeye_stability_pipeline_recovery_30d
        )
        SELECT
          c.avg_run_success_rate_pct_30d,
          p.avg_pipeline_success_rate_pct_30d,
          p.total_non_successful_runs_30d,
          p.avg_pipeline_runtime_minutes,
          l.ack_breach_pct AS latest_ack_breach_pct,
          l.open_issue_backlog AS latest_open_issue_backlog,
          l.repeat_failure_metrics_7d AS latest_repeat_failure_metrics_7d,
          d.stale_monitor_pct,
          d.repeat_failure_pool,
          d.standardized_monitor_pct,
          d.total_unmonitored_fields,
          d.debt_pressure_index,
          d.debt_status
        FROM control_avg c
        CROSS JOIN control_latest l
        CROSS JOIN pipeline p
        CROSS JOIN analytics.bigeye_stability_monitor_debt_current d;
        """
    )


def main() -> None:
    args = parse_args()
    if not args.reporting_only and (not args.source_database or not args.source_schema):
        raise ValueError("Set BIGEYE_SNOWFLAKE_DATABASE and BIGEYE_SNOWFLAKE_SCHEMA (or pass --source-*)")

    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc)

    pg_conn = pg_connect()
    pg_cur = pg_conn.cursor()
    sf_conn = None
    sf_cur = None

    total_inserted = 0
    try:
        if args.reporting_only:
            print("reporting-only mode: rebuilding analytics views from local Postgres tables")
        else:
            sf_conn = sf_connect()
            sf_cur = sf_conn.cursor()
            available = discover_objects(sf_cur, args.source_database, args.source_schema)

            missing_core = [name for name in CORE_OBJECTS if name not in available]
            if missing_core:
                raise ValueError(f"Missing required Bigeye objects: {', '.join(missing_core)}")

            ingest_objects = CORE_OBJECTS + [name for name in OPTIONAL_OBJECTS if name in available]
            missing_optional = [name for name in OPTIONAL_OBJECTS if name not in available]
            if missing_optional:
                print(f"Skipping optional objects not present: {', '.join(missing_optional)}")

            for table in ingest_objects:
                inserted = copy_table(
                    sf_cur,
                    pg_cur,
                    args.source_database,
                    args.source_schema,
                    table,
                    args.batch_size,
                )
                total_inserted += inserted
                print(f"loaded object={table} rows={inserted}")

        create_reporting_views(pg_cur)

        finished_at = datetime.now(timezone.utc)
        write_audit(
            pg_cur,
            run_id=run_id,
            pipeline_name=args.pipeline_name,
            status="success",
            started_at=started_at,
            finished_at=finished_at,
            rows_in_batch=total_inserted,
            rows_in_target=total_inserted,
            error_message=None,
        )
        pg_conn.commit()
        print(f"Bigeye share ingest succeeded run_id={run_id} rows={total_inserted}")
    except Exception as exc:
        pg_conn.rollback()
        finished_at = datetime.now(timezone.utc)
        try:
            write_audit(
                pg_cur,
                run_id=run_id,
                pipeline_name=args.pipeline_name,
                status="failed",
                started_at=started_at,
                finished_at=finished_at,
                rows_in_batch=total_inserted,
                rows_in_target=0,
                error_message=str(exc)[:1000],
            )
            pg_conn.commit()
        except Exception:
            pg_conn.rollback()
        raise
    finally:
        pg_cur.close()
        if sf_cur is not None:
            sf_cur.close()
        pg_conn.close()
        if sf_conn is not None:
            sf_conn.close()


if __name__ == "__main__":
    main()
