#!/usr/bin/env python3
"""Profile Bigeye Snowflake share objects for report design."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
from datetime import datetime, timezone
from typing import Any

import snowflake.connector

OBJECT_TYPES = ("BASE TABLE", "VIEW", "MATERIALIZED VIEW")
TIME_CANDIDATE_PRIORITY = [
    "_LOADED_AT_TS",
    "METRIC_RUN_AT",
    "DELTA_METRIC_RUN_AT",
    "ISSUE_CREATED_AT",
    "ISSUE_CLOSED_AT",
    "LAST_RUN_AT",
    "CREATED_AT",
    "UPDATED_AT",
]
STATUS_CANDIDATES = ("METRIC_RUN_STATUS", "ISSUE_CURRENT_STATUS", "METRIC_STATUS")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Profile Bigeye share objects in Snowflake.")
    parser.add_argument("--source-database", default=os.getenv("BIGEYE_SNOWFLAKE_DATABASE", ""))
    parser.add_argument("--source-schema", default=os.getenv("BIGEYE_SNOWFLAKE_SCHEMA", ""))
    parser.add_argument("--output-dir", default="bigeye/output")
    parser.add_argument("--status-limit", type=int, default=8)
    return parser.parse_args()


def require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def normalize_host(raw: str) -> str:
    host = raw.strip()
    if host.startswith("https://"):
        host = host[len("https://") :]
    if host.startswith("http://"):
        host = host[len("http://") :]
    return host.rstrip("/")


def derive_account_from_host(host: str) -> str:
    normalized = normalize_host(host)
    marker = ".snowflakecomputing.com"
    if normalized.endswith(marker):
        return normalized[: -len(marker)]
    return normalized.split(".", 1)[0]


def connect() -> snowflake.connector.SnowflakeConnection:
    user = require_env("SNOWFLAKE_USER")
    password = require_env("SNOWFLAKE_PASSWORD")
    warehouse = require_env("SNOWFLAKE_WAREHOUSE")
    role = os.getenv("SNOWFLAKE_ROLE")
    database = os.getenv("BIGEYE_SNOWFLAKE_DATABASE", "").strip() or None

    account = os.getenv("SNOWFLAKE_ACCOUNT", "").strip()
    host = os.getenv("SNOWFLAKE_HOST", "").strip()
    if not account and host:
        account = derive_account_from_host(host)

    return snowflake.connector.connect(
        account=account or require_env("SNOWFLAKE_ACCOUNT"),
        user=user,
        password=password,
        warehouse=warehouse,
        role=role,
        database=database,
    )


def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def iso(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()
    return str(value)


def list_objects(cur: Any, database: str, schema: str) -> list[dict[str, str]]:
    quoted_db = quote_ident(database)
    query = f"""
        SELECT table_name, table_type
        FROM {quoted_db}.information_schema.tables
        WHERE table_schema = %s
          AND table_type IN ({", ".join(["%s"] * len(OBJECT_TYPES))})
        ORDER BY table_name
    """
    cur.execute(query, (schema, *OBJECT_TYPES))
    return [{"name": row[0], "type": row[1]} for row in cur.fetchall()]


def fetch_columns(cur: Any, database: str, schema: str, obj_name: str) -> list[dict[str, str]]:
    quoted_db = quote_ident(database)
    query = f"""
        SELECT column_name, data_type, is_nullable
        FROM {quoted_db}.information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position
    """
    cur.execute(query, (schema, obj_name))
    return [{"name": row[0], "type": row[1], "nullable": row[2]} for row in cur.fetchall()]


def fetch_scalar(cur: Any, query: str) -> Any:
    cur.execute(query)
    row = cur.fetchone()
    return row[0] if row else None


def fetch_top_counts(cur: Any, query: str) -> list[dict[str, Any]]:
    cur.execute(query)
    return [{"value": row[0], "count": int(row[1])} for row in cur.fetchall()]


def pick_time_columns(columns: list[dict[str, str]]) -> list[str]:
    names = {c["name"]: c for c in columns}
    ordered: list[str] = [name for name in TIME_CANDIDATE_PRIORITY if name in names]
    for c in columns:
        dtype = c["type"].upper()
        if c["name"] not in ordered and ("TIMESTAMP" in dtype or dtype == "DATE"):
            ordered.append(c["name"])
    return ordered[:3]


def profile_object(
    cur: Any,
    database: str,
    schema: str,
    obj: dict[str, str],
    status_limit: int,
) -> dict[str, Any]:
    obj_name = obj["name"]
    from_ref = f'{quote_ident(database)}.{quote_ident(schema)}.{quote_ident(obj_name)}'
    columns = fetch_columns(cur, database, schema, obj_name)

    column_names = [c["name"] for c in columns]
    id_columns = [name for name in column_names if name.upper().endswith("_ID") or name.upper() == "ID"]
    time_columns = pick_time_columns(columns)

    result: dict[str, Any] = {
        "name": obj_name,
        "type": obj["type"],
        "column_count": len(columns),
        "columns": columns,
        "id_columns": id_columns,
        "time_columns": time_columns,
    }

    try:
        result["row_count"] = int(fetch_scalar(cur, f"SELECT COUNT(*) FROM {from_ref}"))
    except Exception as exc:  # noqa: BLE001
        result["row_count"] = None
        result["row_count_error"] = str(exc)

    if "WORKSPACE_ID" in column_names:
        try:
            result["workspace_count"] = int(
                fetch_scalar(cur, f"SELECT COUNT(DISTINCT WORKSPACE_ID) FROM {from_ref}")
            )
        except Exception as exc:  # noqa: BLE001
            result["workspace_count"] = None
            result["workspace_count_error"] = str(exc)

    time_windows: dict[str, dict[str, str | None]] = {}
    for col in time_columns:
        try:
            cur.execute(
                f"SELECT MIN({quote_ident(col)}), MAX({quote_ident(col)}) FROM {from_ref}"
            )
            min_v, max_v = cur.fetchone()
            time_windows[col] = {"min": iso(min_v), "max": iso(max_v)}
        except Exception as exc:  # noqa: BLE001
            time_windows[col] = {"min": None, "max": None, "error": str(exc)}
    if time_windows:
        result["time_windows"] = time_windows

    for status_col in STATUS_CANDIDATES:
        if status_col in column_names:
            try:
                top = fetch_top_counts(
                    cur,
                    (
                        f"SELECT {quote_ident(status_col)}, COUNT(*) "
                        f"FROM {from_ref} "
                        f"GROUP BY 1 ORDER BY 2 DESC NULLS LAST LIMIT {status_limit}"
                    ),
                )
                result["status_distribution"] = {"column": status_col, "top_values": top}
            except Exception as exc:  # noqa: BLE001
                result["status_distribution"] = {"column": status_col, "error": str(exc)}
            break

    return result


def join_key_summary(objects: list[dict[str, Any]]) -> dict[str, list[str]]:
    key_to_objects: dict[str, list[str]] = {}
    for obj in objects:
        for key in obj.get("id_columns", []):
            key_to_objects.setdefault(key, []).append(obj["name"])
    return {k: sorted(v) for k, v in sorted(key_to_objects.items()) if len(v) > 1}


def coverage_summary(objects: list[dict[str, Any]]) -> dict[str, Any]:
    total_rows = 0
    for obj in objects:
        rc = obj.get("row_count")
        if isinstance(rc, int):
            total_rows += rc

    top_objects = sorted(
        [o for o in objects if isinstance(o.get("row_count"), int)],
        key=lambda o: o["row_count"],
        reverse=True,
    )[:8]

    return {
        "object_count": len(objects),
        "objects_with_rows": sum(1 for o in objects if isinstance(o.get("row_count"), int)),
        "total_rows_profiled": total_rows,
        "top_objects_by_rows": [
            {"name": o["name"], "type": o["type"], "row_count": o["row_count"]} for o in top_objects
        ],
    }


def report_recommendations(object_names: set[str]) -> list[str]:
    recs: list[str] = []
    if {"FACT_METRIC_RUN", "DIM_METRIC"} <= object_names:
        recs.append(
            "Build reliability scorecards by workspace/dataset using FACT_METRIC_RUN joined to DIM_METRIC."
        )
    if {"DIM_ISSUE", "FACT_METRIC_RUN"} <= object_names:
        recs.append(
            "Add incident burden views: open issue aging, priority-weighted backlog, and failed-run correlation."
        )
    if {"AGG_WORKSPACE_MONTHLY"} <= object_names:
        recs.append(
            "Publish executive coverage KPIs from AGG_WORKSPACE_MONTHLY with billable coverage trend."
        )
    if {"FACT_TABLE_PROFILE", "FACT_COLUMN_PROFILE"} <= object_names:
        recs.append(
            "Add data quality profiling pack for row-count drift, null-rate outliers, and schema-level health."
        )
    if {"FACT_WORKSPACE_ACCESS"} <= object_names:
        recs.append(
            "Add governance/access reporting with user activity and workspace access footprint over time."
        )
    if {"FACT_METRIC_REVISION_HISTORY", "DIM_TEMPLATE"} <= object_names:
        recs.append(
            "Add change-management reporting for metric template adoption and revision churn."
        )
    return recs


def markdown_report(
    *,
    database: str,
    schema: str,
    account: str,
    role: str | None,
    warehouse: str | None,
    profiled_at: str,
    objects: list[dict[str, Any]],
    coverage: dict[str, Any],
    join_keys: dict[str, list[str]],
    recommendations: list[str],
) -> str:
    lines: list[str] = []
    lines.append("# Bigeye Share Profile")
    lines.append("")
    lines.append(f"- Profiled At (UTC): `{profiled_at}`")
    lines.append(f"- Account: `{account}`")
    lines.append(f"- Role: `{role or 'N/A'}`")
    lines.append(f"- Warehouse: `{warehouse or 'N/A'}`")
    lines.append(f"- Database.Schema: `{database}.{schema}`")
    lines.append("")
    lines.append("## Coverage Summary")
    lines.append("")
    lines.append(f"- Objects discovered: `{coverage['object_count']}`")
    lines.append(f"- Objects with row counts: `{coverage['objects_with_rows']}`")
    lines.append(f"- Total rows profiled: `{coverage['total_rows_profiled']}`")
    lines.append("")
    lines.append("## Object Inventory")
    lines.append("")
    lines.append("| Object | Type | Columns | Rows | Workspaces | Primary Time Column | Latest Value |")
    lines.append("|---|---|---:|---:|---:|---|---|")
    for obj in objects:
        latest = ""
        primary_time = ""
        if obj.get("time_columns"):
            primary_time = obj["time_columns"][0]
            tw = obj.get("time_windows", {}).get(primary_time, {})
            latest = tw.get("max") or ""
        lines.append(
            "| "
            + " | ".join(
                [
                    obj["name"],
                    obj["type"],
                    str(obj["column_count"]),
                    str(obj.get("row_count") if obj.get("row_count") is not None else "n/a"),
                    str(obj.get("workspace_count") if obj.get("workspace_count") is not None else "n/a"),
                    primary_time or "n/a",
                    latest or "n/a",
                ]
            )
            + " |"
        )
    lines.append("")
    lines.append("## Join Keys Shared Across Objects")
    lines.append("")
    if join_keys:
        for key, names in join_keys.items():
            lines.append(f"- `{key}`: {', '.join(f'`{name}`' for name in names)}")
    else:
        lines.append("- No shared join keys detected.")
    lines.append("")
    lines.append("## Recommended Report Packs")
    lines.append("")
    if recommendations:
        for rec in recommendations:
            lines.append(f"- {rec}")
    else:
        lines.append("- No recommendations generated.")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    if not args.source_database or not args.source_schema:
        raise ValueError("Set BIGEYE_SNOWFLAKE_DATABASE and BIGEYE_SNOWFLAKE_SCHEMA (or pass --source-*)")

    output_dir = pathlib.Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT CURRENT_ACCOUNT(), CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE()")
        account, user, role, warehouse = cur.fetchone()

        objects = list_objects(cur, args.source_database, args.source_schema)
        if not objects:
            raise ValueError(f"No objects found in {args.source_database}.{args.source_schema}")

        profiled: list[dict[str, Any]] = []
        for obj in objects:
            profiled.append(profile_object(cur, args.source_database, args.source_schema, obj, args.status_limit))
            print(f"profiled object={obj['name']}")

        join_keys = join_key_summary(profiled)
        coverage = coverage_summary(profiled)
        names = {o["name"] for o in profiled}
        recommendations = report_recommendations(names)
        profiled_at = datetime.now(timezone.utc).isoformat()

        payload = {
            "profiled_at": profiled_at,
            "connection": {
                "account": account,
                "user": user,
                "role": role,
                "warehouse": warehouse,
                "database": args.source_database,
                "schema": args.source_schema,
            },
            "coverage": coverage,
            "join_keys": join_keys,
            "recommendations": recommendations,
            "objects": profiled,
        }

        json_path = output_dir / "bigeye_share_profile.json"
        md_path = output_dir / "bigeye_share_profile.md"
        json_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        md_path.write_text(
            markdown_report(
                database=args.source_database,
                schema=args.source_schema,
                account=account,
                role=role,
                warehouse=warehouse,
                profiled_at=profiled_at,
                objects=profiled,
                coverage=coverage,
                join_keys=join_keys,
                recommendations=recommendations,
            ),
            encoding="utf-8",
        )

        print("Bigeye share profile complete.")
        print(f"Wrote {json_path}")
        print(f"Wrote {md_path}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
