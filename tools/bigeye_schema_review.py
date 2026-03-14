#!/usr/bin/env python3
"""Generate a Snowflake schema review and catalog template for human descriptions."""

from __future__ import annotations

import argparse
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import snowflake.connector


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create schema review artifacts and a catalog-ready column description template."
    )
    parser.add_argument("--database", default=os.getenv("BIGEYE_SNOWFLAKE_DATABASE", "BIGEYE"))
    parser.add_argument("--schema", default=os.getenv("BIGEYE_SNOWFLAKE_SCHEMA", "SUNDT"))
    parser.add_argument("--output-dir", default="bigeye/output")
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


def sf_connect() -> snowflake.connector.SnowflakeConnection:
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


def human_title(raw: str) -> str:
    return " ".join(part for part in raw.replace("_", " ").strip().split()).title()


def fetch_objects(cur: Any, database: str, schema: str) -> list[dict[str, Any]]:
    quoted_db = quote_ident(database)
    query = f"""
        SELECT table_name, table_type
        FROM {quoted_db}.information_schema.tables
        WHERE table_schema = %s
          AND table_type IN ('BASE TABLE', 'VIEW', 'MATERIALIZED VIEW')
        ORDER BY table_name
    """
    cur.execute(query, (schema,))
    return [{"object_name": row[0], "object_type": row[1]} for row in cur.fetchall()]


def fetch_columns(cur: Any, database: str, schema: str, object_name: str) -> list[dict[str, Any]]:
    quoted_db = quote_ident(database)
    query = f"""
        SELECT
          ordinal_position,
          column_name,
          data_type,
          is_nullable,
          comment
        FROM {quoted_db}.information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position
    """
    cur.execute(query, (schema, object_name))
    return [
        {
            "ordinal_position": int(row[0]),
            "column_name": row[1],
            "data_type": row[2],
            "is_nullable": row[3],
            "source_comment": row[4] or "",
        }
        for row in cur.fetchall()
    ]


def type_summary(columns: list[dict[str, Any]]) -> dict[str, int]:
    out = {"string_like": 0, "numeric_like": 0, "temporal_like": 0, "boolean_like": 0, "other": 0}
    for col in columns:
        dtype = col["data_type"].upper()
        if any(token in dtype for token in ("CHAR", "TEXT", "STRING")):
            out["string_like"] += 1
        elif any(token in dtype for token in ("NUMBER", "NUMERIC", "DECIMAL", "INT", "FLOAT", "DOUBLE")):
            out["numeric_like"] += 1
        elif any(token in dtype for token in ("DATE", "TIME", "TIMESTAMP")):
            out["temporal_like"] += 1
        elif "BOOLEAN" in dtype:
            out["boolean_like"] += 1
        else:
            out["other"] += 1
    return out


def write_catalog_csv(path: Path, objects: list[dict[str, Any]]) -> None:
    fields = [
        "object_name",
        "object_type",
        "column_name",
        "data_type",
        "is_nullable",
        "source_comment",
        "human_title",
        "human_description",
        "semantic_role",
        "pii_classification",
        "business_owner",
    ]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for obj in objects:
            for col in obj["columns"]:
                writer.writerow(
                    {
                        "object_name": obj["object_name"],
                        "object_type": obj["object_type"],
                        "column_name": col["column_name"],
                        "data_type": col["data_type"],
                        "is_nullable": col["is_nullable"],
                        "source_comment": col["source_comment"],
                        "human_title": human_title(col["column_name"]),
                        "human_description": "",
                        "semantic_role": "",
                        "pii_classification": "",
                        "business_owner": "",
                    }
                )


def write_review_markdown(path: Path, *, database: str, schema: str, objects: list[dict[str, Any]], generated_at: str) -> None:
    lines: list[str] = []
    lines.append("# Snowflake Schema Review")
    lines.append("")
    lines.append(f"- Generated At (UTC): `{generated_at}`")
    lines.append(f"- Database.Schema: `{database}.{schema}`")
    lines.append(f"- Objects Reviewed: `{len(objects)}`")
    lines.append(f"- Total Columns: `{sum(len(o['columns']) for o in objects)}`")
    lines.append("")
    lines.append("## Object Inventory")
    lines.append("")
    lines.append("| Object | Type | Columns | String | Numeric | Temporal | Boolean | Other |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for obj in objects:
        ts = obj["type_summary"]
        lines.append(
            "| "
            + " | ".join(
                [
                    obj["object_name"],
                    obj["object_type"],
                    str(len(obj["columns"])),
                    str(ts["string_like"]),
                    str(ts["numeric_like"]),
                    str(ts["temporal_like"]),
                    str(ts["boolean_like"]),
                    str(ts["other"]),
                ]
            )
            + " |"
        )
    lines.append("")
    lines.append("## Column-Level Review")
    lines.append("")
    for obj in objects:
        lines.append(f"### {obj['object_name']} ({obj['object_type']})")
        lines.append("")
        lines.append("| # | Column | Data Type | Nullable | Source Comment | Suggested Title |")
        lines.append("|---:|---|---|---|---|---|")
        for col in obj["columns"]:
            lines.append(
                "| "
                + " | ".join(
                    [
                        str(col["ordinal_position"]),
                        col["column_name"],
                        col["data_type"],
                        col["is_nullable"],
                        (col["source_comment"] or "").replace("\n", " "),
                        human_title(col["column_name"]),
                    ]
                )
                + " |"
            )
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    conn = sf_connect()
    try:
        cur = conn.cursor()
        objects = fetch_objects(cur, args.database, args.schema)
        if not objects:
            raise ValueError(f"No objects found for {args.database}.{args.schema}")

        for obj in objects:
            obj["columns"] = fetch_columns(cur, args.database, args.schema, obj["object_name"])
            obj["type_summary"] = type_summary(obj["columns"])

        generated_at = datetime.now(timezone.utc).isoformat()
        payload = {
            "generated_at": generated_at,
            "database": args.database,
            "schema": args.schema,
            "object_count": len(objects),
            "total_columns": sum(len(o["columns"]) for o in objects),
            "objects": objects,
        }

        schema_lower = args.schema.lower()
        json_path = output_dir / f"{schema_lower}_schema_review.json"
        md_path = output_dir / f"{schema_lower}_schema_review.md"
        csv_path = output_dir / f"{schema_lower}_column_catalog_template.csv"

        json_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        write_review_markdown(md_path, database=args.database, schema=args.schema, objects=objects, generated_at=generated_at)
        write_catalog_csv(csv_path, objects)

        print("Schema review complete.")
        print(f"Wrote {json_path}")
        print(f"Wrote {md_path}")
        print(f"Wrote {csv_path}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
