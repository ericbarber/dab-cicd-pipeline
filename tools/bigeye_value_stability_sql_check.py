from __future__ import annotations

import os
import sys

import psycopg2


REQUIRED_VIEWS = [
    "bigeye_value_realization_monthly",
    "bigeye_value_driver_breakdown_current",
    "bigeye_value_billable_asset_rank_current",
    "bigeye_value_roi_scorecard",
    "bigeye_stability_daily_control_tower_30d",
    "bigeye_stability_pipeline_recovery_30d",
    "bigeye_stability_monitor_debt_current",
    "bigeye_stability_scorecard",
]


def main() -> int:
    conn = psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        user=os.getenv("PGUSER", "pipeline"),
        password=os.getenv("PGPASSWORD", "pipeline"),
        dbname=os.getenv("PGDATABASE", "pipeline"),
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT table_name
                FROM information_schema.views
                WHERE table_schema = 'analytics'
                  AND table_name = ANY(%s)
                ORDER BY table_name
                """,
                (REQUIRED_VIEWS,),
            )
            found = [row[0] for row in cur.fetchall()]

        missing = [name for name in REQUIRED_VIEWS if name not in found]
        if missing:
            print("missing views:")
            for name in missing:
                print(f"- analytics.{name}")
            return 1

        print(f"value/stability views defined: {len(found)}")
        for name in found:
            print(f"- analytics.{name}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
