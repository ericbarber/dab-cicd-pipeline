#!/usr/bin/env python3
"""Check that phase 1 Bigeye v2 SQL views are defined in the reporting builder."""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src' / 'jobs' / 'bigeye_share_ingest.py'

REQUIRED_VIEWS = [
    'analytics.bigeye_v2_it_trusted_coverage_score',
    'analytics.bigeye_v2_it_enterprise_risk_index',
    'analytics.bigeye_v2_it_governance_drift_rate_30d',
    'analytics.bigeye_v2_pm_backlog_flow_30d',
    'analytics.bigeye_v2_pm_issue_ack_breach_pct_7d',
    'analytics.bigeye_v2_pm_issue_close_breach_pct_30d',
    'analytics.bigeye_v2_pm_incident_impact_backlog',
    'analytics.bigeye_v2_es_monitor_change_churn_30d',
    'analytics.bigeye_v2_es_standardized_monitor_pct',
    'analytics.bigeye_v2_es_stale_monitor_pct',
    'analytics.bigeye_v2_es_failure_by_metric_category_30d',
    'analytics.bigeye_v2_sa_pipeline_success_rate_30d',
    'analytics.bigeye_v2_sa_pipeline_failure_burst_count_7d',
    'analytics.bigeye_v2_sa_operational_exception_queue',
    'analytics.bigeye_v2_se_linked_column_coverage_pct',
    'analytics.bigeye_v2_se_monitor_repeat_failure_count_30d',
    'analytics.bigeye_v2_se_template_usage_by_metric_type',
    'analytics.bigeye_v2_se_threshold_configuration_mix',
    'analytics.bigeye_v2_se_profiled_unmonitored_field_count',
    'analytics.bigeye_v2_it_director_scorecard',
    'analytics.bigeye_v2_it_director_narrative',
    'analytics.bigeye_v2_project_manager_scorecard',
    'analytics.bigeye_v2_project_manager_narrative',
    'analytics.bigeye_v2_engineering_senior_scorecard',
    'analytics.bigeye_v2_engineering_senior_narrative',
    'analytics.bigeye_v2_system_admin_scorecard',
    'analytics.bigeye_v2_system_admin_narrative',
    'analytics.bigeye_v2_system_engineer_scorecard',
    'analytics.bigeye_v2_system_engineer_narrative',
]


def main() -> int:
    text = SOURCE.read_text()
    missing = [view for view in REQUIRED_VIEWS if view not in text]
    if missing:
        for view in missing:
            print(f'missing: {view}', file=sys.stderr)
        return 1
    print('Bigeye v2 SQL contract check passed.')
    print(f'views defined: {len(REQUIRED_VIEWS)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
