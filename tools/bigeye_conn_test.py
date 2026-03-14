#!/usr/bin/env python3
"""Validate Snowflake connectivity and Bigeye share object visibility."""

from __future__ import annotations

import os
import sys

import snowflake.connector

EXPECTED_OBJECTS = {
    "DIM_METRIC",
    "FACT_METRIC_RUN",
    "DIM_ISSUE",
    "DIM_COLLECTION",
    "FACT_COLLECTION_METRIC",
    "DIM_DELTA",
    "FACT_DELTA_RUN",
    "AGG_WORKSPACE_MONTHLY",
}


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


def main() -> int:
    database = require_env("BIGEYE_SNOWFLAKE_DATABASE")
    schema = require_env("BIGEYE_SNOWFLAKE_SCHEMA")

    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT CURRENT_ACCOUNT(), CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE()")
        account, user, role, warehouse = cur.fetchone()

        quoted_db = '"' + database.replace('"', '""') + '"'
        query = f"""
            SELECT table_name
            FROM {quoted_db}.information_schema.tables
            WHERE table_schema = %s
              AND table_type IN ('BASE TABLE', 'VIEW', 'MATERIALIZED VIEW')
        """
        cur.execute(query, (schema,))
        found = {row[0] for row in cur.fetchall()}

        missing = sorted(EXPECTED_OBJECTS - found)

        print("Connection succeeded.")
        print(f"Account: {account}")
        print(f"User: {user}")
        print(f"Role: {role}")
        print(f"Warehouse: {warehouse}")
        print(f"Database.Schema: {database}.{schema}")
        print(f"Found expected objects: {len(EXPECTED_OBJECTS) - len(missing)}/{len(EXPECTED_OBJECTS)}")
        if missing:
            print("Missing objects:")
            for obj in missing:
                print(f"- {obj}")
            return 2

        print("All expected Bigeye objects are visible.")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"bigeye-conn-test failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
