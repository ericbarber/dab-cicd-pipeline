#!/usr/bin/env python3
"""Service-account connector demo: Keycloak token -> protected API -> Postgres upsert."""

from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone

import psycopg2
import requests


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Connector ingest via OAuth2 client credentials.")
    parser.add_argument("--pipeline-name", default="service_account_connector_pipeline")
    parser.add_argument("--keycloak-url", default="http://keycloak:8080")
    parser.add_argument("--keycloak-realm", default="local-pipeline")
    parser.add_argument("--client-id", default="connector-client")
    parser.add_argument("--client-secret", default="connector-secret")
    parser.add_argument("--api-url", default="http://mock-api:8000/v1/events")
    parser.add_argument("--since-days", type=int, default=1)
    parser.add_argument("--pg-host", default="postgres")
    parser.add_argument("--pg-port", type=int, default=5432)
    parser.add_argument("--pg-db", default="pipeline")
    parser.add_argument("--pg-user", default="pipeline")
    parser.add_argument("--pg-password", default="pipeline")
    return parser.parse_args()


def token_url(base_url: str, realm: str) -> str:
    return f"{base_url}/realms/{realm}/protocol/openid-connect/token"


def fetch_access_token(args: argparse.Namespace) -> str:
    response = requests.post(
        token_url(args.keycloak_url, args.keycloak_realm),
        data={
            "grant_type": "client_credentials",
            "client_id": args.client_id,
            "client_secret": args.client_secret,
        },
        timeout=10,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def fetch_events(args: argparse.Namespace, access_token: str) -> list[dict]:
    response = requests.get(
        args.api_url,
        headers={"Authorization": f"Bearer {access_token}"},
        params={"since_days": max(1, args.since_days)},
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    return payload.get("events", [])


def ensure_tables(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(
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

            CREATE TABLE IF NOT EXISTS analytics.connector_events (
              event_id text PRIMARY KEY,
              source_api text NOT NULL,
              region text NOT NULL,
              channel text NOT NULL,
              entity text NOT NULL,
              metric_date date NOT NULL,
              metric_value double precision NOT NULL,
              payload jsonb NOT NULL,
              received_at timestamptz NOT NULL DEFAULT NOW()
            );
            """
        )
    conn.commit()


def upsert_events(conn, events: list[dict]) -> int:
    if not events:
        return 0
    with conn.cursor() as cur:
        for ev in events:
            cur.execute(
                """
                INSERT INTO analytics.connector_events (
                  event_id, source_api, region, channel, entity, metric_date, metric_value, payload, received_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)
                ON CONFLICT (event_id)
                DO UPDATE SET
                  metric_value = EXCLUDED.metric_value,
                  payload = EXCLUDED.payload,
                  received_at = EXCLUDED.received_at
                """,
                (
                    ev["event_id"],
                    ev.get("source_api", "mock-api"),
                    ev["region"],
                    ev["channel"],
                    ev["entity"],
                    ev["metric_date"],
                    float(ev["metric_value"]),
                    json.dumps(ev),
                    datetime.now(timezone.utc),
                ),
            )
    conn.commit()
    return len(events)


def target_row_count(conn) -> int:
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM analytics.connector_events")
        return int(cur.fetchone()[0])


def write_run_audit(
    conn,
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
    with conn.cursor() as cur:
        cur.execute(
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
    conn.commit()


def main() -> None:
    args = parse_args()
    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc)

    conn = psycopg2.connect(
        host=args.pg_host,
        port=args.pg_port,
        dbname=args.pg_db,
        user=args.pg_user,
        password=args.pg_password,
    )

    try:
        ensure_tables(conn)
        token = fetch_access_token(args)
        events = fetch_events(args, token)
        rows_in_batch = upsert_events(conn, events)
        rows_in_target = target_row_count(conn)
        finished_at = datetime.now(timezone.utc)

        write_run_audit(
            conn,
            run_id=run_id,
            pipeline_name=args.pipeline_name,
            status="success",
            started_at=started_at,
            finished_at=finished_at,
            rows_in_batch=rows_in_batch,
            rows_in_target=rows_in_target,
            error_message=None,
        )

        print(
            f"Connector ingest success run_id={run_id} "
            f"rows_in_batch={rows_in_batch} rows_in_target={rows_in_target}"
        )
    except Exception as exc:
        finished_at = datetime.now(timezone.utc)
        write_run_audit(
            conn,
            run_id=run_id,
            pipeline_name=args.pipeline_name,
            status="failed",
            started_at=started_at,
            finished_at=finished_at,
            rows_in_batch=0,
            rows_in_target=target_row_count(conn) if conn else 0,
            error_message=str(exc)[:1000],
        )
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
