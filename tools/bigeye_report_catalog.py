#!/usr/bin/env python3
"""Generate Bigeye reporting relationship map and opportunity catalog."""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psycopg2

ID_SUFFIX = "_id"
TIME_CANDIDATES = [
    "run_day",
    "metric_run_at",
    "delta_metric_run_at",
    "issue_created_at",
    "issue_closed_at",
    "last_run_at",
    "metric_run_month_date",
    "metric_run_month",
    "_loaded_at_ts",
    "latest_loaded_at",
    "started_at",
    "finished_at",
]


@dataclass
class Asset:
    schema: str
    name: str
    obj_type: str
    row_count: int | None
    columns: list[str]
    id_columns: list[str]
    time_columns: list[str]

    @property
    def fq(self) -> str:
        return f"{self.schema}.{self.name}"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build Bigeye relationship map and report opportunity matrix from Postgres.")
    p.add_argument("--output-dir", default="bigeye/output")
    p.add_argument("--target-schemas", default="bigeye,analytics", help="Comma-separated schemas to profile")
    p.add_argument("--include-pipeline-runs", action="store_true", help="Include analytics.pipeline_runs even if not bigeye_*")
    return p.parse_args()


def pg_connect() -> psycopg2.extensions.connection:
    try:
        return psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            dbname=os.getenv("POSTGRES_DB", "pipeline"),
            user=os.getenv("POSTGRES_USER", "pipeline"),
            password=os.getenv("POSTGRES_PASSWORD", "pipeline"),
        )
    except psycopg2.OperationalError as exc:
        host = os.getenv("POSTGRES_HOST", "localhost")
        port = os.getenv("POSTGRES_PORT", "5432")
        db = os.getenv("POSTGRES_DB", "pipeline")
        user = os.getenv("POSTGRES_USER", "pipeline")
        raise RuntimeError(
            f"Could not connect to Postgres at {host}:{port}/{db} as {user}. "
            "Ensure POSTGRES_* values in bigeye/.env target the database where bigeye-ingest loaded data."
        ) from exc


def list_assets(cur: Any, target_schemas: list[str], include_pipeline_runs: bool) -> list[tuple[str, str, str]]:
    cur.execute(
        """
        SELECT table_schema, table_name, table_type
        FROM information_schema.tables
        WHERE table_schema = ANY(%s)
          AND (
            table_schema = 'bigeye'
            OR (table_schema = 'analytics' AND table_name LIKE 'bigeye%%')
            OR (%s AND table_schema = 'analytics' AND table_name = 'pipeline_runs')
          )
        ORDER BY table_schema, table_name
        """,
        (target_schemas, include_pipeline_runs),
    )
    return [(r[0], r[1], r[2]) for r in cur.fetchall()]


def list_columns(cur: Any, schema: str, table: str) -> list[str]:
    cur.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = %s AND table_name = %s
        ORDER BY ordinal_position
        """,
        (schema, table),
    )
    return [r[0] for r in cur.fetchall()]


def safe_row_count(cur: Any, schema: str, table: str) -> int | None:
    try:
        cur.execute(f'SELECT COUNT(*) FROM "{schema}"."{table}"')
        return int(cur.fetchone()[0])
    except Exception:
        return None


def build_assets(cur: Any, target_schemas: list[str], include_pipeline_runs: bool) -> list[Asset]:
    assets: list[Asset] = []
    for schema, table, obj_type in list_assets(cur, target_schemas, include_pipeline_runs):
        cols = list_columns(cur, schema, table)
        id_cols = [c for c in cols if c.endswith(ID_SUFFIX) or c == "id"]
        time_cols = [c for c in cols if c in TIME_CANDIDATES or c.endswith("_at") or c.endswith("_date")]
        assets.append(
            Asset(
                schema=schema,
                name=table,
                obj_type=obj_type,
                row_count=safe_row_count(cur, schema, table),
                columns=cols,
                id_columns=id_cols,
                time_columns=time_cols,
            )
        )
    return assets


def build_relationships(assets: list[Asset]) -> list[dict[str, Any]]:
    rels: list[dict[str, Any]] = []
    for i, left in enumerate(assets):
        left_ids = set(left.id_columns)
        if not left_ids:
            continue
        for right in assets[i + 1 :]:
            shared = sorted(left_ids.intersection(right.id_columns))
            if not shared:
                continue
            rels.append(
                {
                    "left": left.fq,
                    "right": right.fq,
                    "shared_keys": shared,
                    "strength": len(shared),
                }
            )
    rels.sort(key=lambda r: (-r["strength"], r["left"], r["right"]))
    return rels


def find_asset(assets: list[Asset], fq_name: str) -> Asset | None:
    for a in assets:
        if a.fq == fq_name:
            return a
    return None


def freshness_signal(assets: list[Asset], fq_name: str) -> str:
    a = find_asset(assets, fq_name)
    if not a:
        return "missing"
    return "present" if a.time_columns else "no_time"


def has_assets(assets: list[Asset], names: list[str]) -> bool:
    all_fq = {a.fq for a in assets}
    return all(name in all_fq for name in names)


def build_opportunities(assets: list[Asset]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = [
        {
            "report": "Engineering Reliability Trend",
            "question": "Are monitoring runs healthy day over day and where are failures concentrated?",
            "primary_assets": [
                "analytics.bigeye_engineering_pass_rate_trend_30d",
                "analytics.bigeye_engineering_dataset_failure",
            ],
            "audience": "Data Engineering",
            "owner": "Monitoring Operations",
            "suggested_visuals": ["timeseries line", "ranked bar", "detail table"],
            "impact": 5,
        },
        {
            "report": "Issue Pressure and Aging",
            "question": "Is issue backlog aging and where does triage bottleneck exist?",
            "primary_assets": [
                "analytics.bigeye_engineering_open_issues",
                "analytics.bigeye_engineering_issue_age",
            ],
            "audience": "Data Engineering",
            "owner": "Incident Management",
            "suggested_visuals": ["stacked bar", "aging trend", "owner backlog table"],
            "impact": 4,
        },
        {
            "report": "Management Coverage Performance",
            "question": "How is billable monitoring coverage trending across workspaces?",
            "primary_assets": [
                "analytics.bigeye_management_workspace_health",
                "analytics.bigeye_management_coverage_trend_monthly",
            ],
            "audience": "Leadership",
            "owner": "Data Platform",
            "suggested_visuals": ["timeseries line", "kpi cards", "heatmap by workspace"],
            "impact": 5,
        },
        {
            "report": "Governance Ownership and Mute Risk",
            "question": "Who owns monitors and where is mute posture elevated?",
            "primary_assets": [
                "analytics.bigeye_governance_metric_ownership",
                "analytics.bigeye_governance_collection_coverage",
            ],
            "audience": "Governance",
            "owner": "Data Governance",
            "suggested_visuals": ["bar by owner", "scatter muted_pct vs metrics_owned", "table drilldown"],
            "impact": 4,
        },
        {
            "report": "DataOps Freshness and Throughput",
            "question": "Are ingest and monitoring pipelines fresh and scaling predictably?",
            "primary_assets": [
                "analytics.bigeye_data_freshness",
                "analytics.bigeye_data_daily_volume_30d",
                "analytics.pipeline_runs",
            ],
            "audience": "DataOps",
            "owner": "Platform Reliability",
            "suggested_visuals": ["freshness lollipop", "timeseries line", "status distribution"],
            "impact": 5,
        },
        {
            "report": "Profile Coverage Expansion",
            "question": "Where can profile/revision/access data unlock additional value?",
            "primary_assets": [
                "bigeye.fact_column_profile",
                "bigeye.fact_table_profile",
                "bigeye.fact_metric_revision_history",
                "bigeye.fact_workspace_access",
            ],
            "audience": "Data Platform",
            "owner": "Monitoring Product",
            "suggested_visuals": ["coverage funnel", "change timeline", "adoption treemap"],
            "impact": 3,
        },
    ]

    results: list[dict[str, Any]] = []
    for c in candidates:
        available = [a for a in c["primary_assets"] if find_asset(assets, a)]
        missing = [a for a in c["primary_assets"] if not find_asset(assets, a)]
        readiness = round((len(available) / max(len(c["primary_assets"]), 1)) * 100, 1)
        freshness = [freshness_signal(assets, a) for a in c["primary_assets"]]
        freshness_score = round((sum(1 for s in freshness if s == "present") / max(len(freshness), 1)) * 100, 1)
        results.append(
            {
                **c,
                "available_assets": available,
                "missing_assets": missing,
                "readiness_pct": readiness,
                "freshness_score_pct": freshness_score,
                "priority_score": round(c["impact"] * (readiness / 100.0) * (0.5 + freshness_score / 200.0), 2),
            }
        )

    results.sort(key=lambda x: (-x["priority_score"], -x["readiness_pct"], x["report"]))
    return results


def summary_kpis(assets: list[Asset], relationships: list[dict[str, Any]], opportunities: list[dict[str, Any]]) -> dict[str, Any]:
    with_rows = [a for a in assets if isinstance(a.row_count, int)]
    return {
        "asset_count": len(assets),
        "assets_with_rows": len(with_rows),
        "total_rows": sum(a.row_count or 0 for a in with_rows),
        "relationship_edges": len(relationships),
        "opportunity_count": len(opportunities),
        "high_priority_opportunities": sum(1 for o in opportunities if o["priority_score"] >= 3.0),
    }


def markdown_report(
    *,
    generated_at: str,
    db_name: str,
    host: str,
    assets: list[Asset],
    relationships: list[dict[str, Any]],
    opportunities: list[dict[str, Any]],
    summary: dict[str, Any],
) -> str:
    lines: list[str] = []
    lines.append("# Bigeye Report Opportunity Catalog")
    lines.append("")
    lines.append(f"- Generated At (UTC): `{generated_at}`")
    lines.append(f"- Postgres Host: `{host}`")
    lines.append(f"- Database: `{db_name}`")
    lines.append("")
    lines.append("## Executive Summary")
    lines.append("")
    lines.append(f"- Assets Profiled: `{summary['asset_count']}`")
    lines.append(f"- Assets with Rows: `{summary['assets_with_rows']}`")
    lines.append(f"- Total Rows: `{summary['total_rows']}`")
    lines.append(f"- Relationship Edges: `{summary['relationship_edges']}`")
    lines.append(f"- Report Opportunities: `{summary['opportunity_count']}`")
    lines.append(f"- High Priority Opportunities: `{summary['high_priority_opportunities']}`")
    lines.append("")

    lines.append("## Asset Inventory")
    lines.append("")
    lines.append("| Asset | Type | Rows | ID Keys | Time Columns |")
    lines.append("|---|---|---:|---|---|")
    for a in assets:
        lines.append(
            f"| `{a.fq}` | {a.obj_type} | {a.row_count if a.row_count is not None else 'n/a'} | "
            f"{', '.join(a.id_columns) if a.id_columns else 'n/a'} | "
            f"{', '.join(a.time_columns[:4]) if a.time_columns else 'n/a'} |"
        )
    lines.append("")

    lines.append("## Relationship Map")
    lines.append("")
    lines.append("| Left | Right | Shared Keys | Strength |")
    lines.append("|---|---|---|---:|")
    for rel in relationships[:60]:
        lines.append(
            f"| `{rel['left']}` | `{rel['right']}` | {', '.join(rel['shared_keys'])} | {rel['strength']} |"
        )
    lines.append("")

    lines.append("## Opportunity Matrix")
    lines.append("")
    lines.append("| Report | Audience | Readiness | Freshness | Priority | Primary Assets | Missing Assets | Suggested Visuals |")
    lines.append("|---|---|---:|---:|---:|---|---|---|")
    for o in opportunities:
        lines.append(
            "| "
            + " | ".join(
                [
                    o["report"],
                    o["audience"],
                    f"{o['readiness_pct']}%",
                    f"{o['freshness_score_pct']}%",
                    str(o["priority_score"]),
                    "; ".join(f"`{a}`" for a in o["available_assets"]) or "n/a",
                    "; ".join(f"`{a}`" for a in o["missing_assets"]) or "n/a",
                    "; ".join(o["suggested_visuals"]),
                ]
            )
            + " |"
        )
    lines.append("")

    lines.append("## Next Build Queue")
    lines.append("")
    top = opportunities[:3]
    for idx, item in enumerate(top, 1):
        lines.append(f"{idx}. `{item['report']}` (priority `{item['priority_score']}`)")
        lines.append(f"   - Question: {item['question']}")
        lines.append(f"   - Owner: {item['owner']}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    target_schemas = [s.strip() for s in args.target_schemas.split(",") if s.strip()]

    conn = pg_connect()
    try:
        cur = conn.cursor()
        assets = build_assets(cur, target_schemas, args.include_pipeline_runs)
        relationships = build_relationships(assets)
        opportunities = build_opportunities(assets)
        summary = summary_kpis(assets, relationships, opportunities)

        generated_at = datetime.now(timezone.utc).isoformat()
        payload = {
            "generated_at": generated_at,
            "connection": {
                "host": os.getenv("POSTGRES_HOST", "localhost"),
                "database": os.getenv("POSTGRES_DB", "pipeline"),
                "schemas": target_schemas,
            },
            "summary": summary,
            "assets": [
                {
                    "schema": a.schema,
                    "name": a.name,
                    "fq": a.fq,
                    "type": a.obj_type,
                    "row_count": a.row_count,
                    "columns": a.columns,
                    "id_columns": a.id_columns,
                    "time_columns": a.time_columns,
                }
                for a in assets
            ],
            "relationships": relationships,
            "opportunities": opportunities,
        }

        json_path = out / "report_opportunities.json"
        md_path = out / "report_opportunities.md"
        json_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        md_path.write_text(
            markdown_report(
                generated_at=generated_at,
                db_name=os.getenv("POSTGRES_DB", "pipeline"),
                host=os.getenv("POSTGRES_HOST", "localhost"),
                assets=assets,
                relationships=relationships,
                opportunities=opportunities,
                summary=summary,
            ),
            encoding="utf-8",
        )

        print("Bigeye report catalog generation complete.")
        print(f"Wrote {json_path}")
        print(f"Wrote {md_path}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
