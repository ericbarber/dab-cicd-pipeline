\pset pager off
\x off

\echo '=== Bigeye V2 Phase 1 | IT Director Scorecard ==='
SELECT
  trusted_coverage_score,
  trusted_coverage_status,
  enterprise_risk_index,
  risk_status,
  governance_drift_rate_pct,
  drift_status
FROM analytics.bigeye_v2_it_director_scorecard
ORDER BY trusted_coverage_score ASC NULLS LAST;

\echo ''
\echo '=== Bigeye V2 Phase 1 | IT Trusted Coverage Score ==='
SELECT
  trusted_coverage_score,
  trusted_coverage_status,
  billable_dataset_coverage_pct,
  billable_run_coverage_pct,
  freshness_active_pct,
  ownership_coverage_pct,
  unmuted_metric_pct,
  enterprise_risk_index
FROM analytics.bigeye_v2_it_trusted_coverage_score
ORDER BY trusted_coverage_score ASC NULLS LAST;

\echo ''
\echo '=== Bigeye V2 Phase 1 | IT Governance Drift ==='
SELECT
  governance_drift_rate_pct,
  drift_status,
  unassigned_metric_pct,
  muted_metric_pct,
  revision_event_rate_pct,
  revision_events_30d
FROM analytics.bigeye_v2_it_governance_drift_rate_30d
ORDER BY governance_drift_rate_pct DESC NULLS LAST;

\echo ''
\echo '=== Bigeye V2 Phase 1 | Project Manager Scorecard ==='
SELECT
  close_breach_pct,
  close_sla_status,
  avg_ack_breach_pct,
  net_backlog_delta_rolling_30d,
  open_high_impact_items,
  top_weighted_backlog_score
FROM analytics.bigeye_v2_project_manager_scorecard
ORDER BY close_breach_pct DESC NULLS LAST;

\echo ''
\echo '=== Bigeye V2 Phase 1 | PM Backlog Flow 30D ==='
SELECT
  issue_day,
  issues_created,
  issues_closed,
  net_backlog_delta,
  net_backlog_delta_rolling_30d,
  backlog_status
FROM analytics.bigeye_v2_pm_backlog_flow_30d
ORDER BY issue_day DESC
LIMIT 30;

\echo ''
\echo '=== Bigeye V2 Phase 1 | PM Ack Breach 7D ==='
SELECT
  issue_day,
  new_issues,
  ack_breach_pct,
  ack_sla_status
FROM analytics.bigeye_v2_pm_issue_ack_breach_pct_7d
ORDER BY issue_day DESC;

\echo ''
\echo '=== Bigeye V2 Phase 1 | PM Close Breach 30D ==='
SELECT
  issues_in_scope,
  issues_closed_within_sla,
  issues_closed_after_sla,
  issues_open_over_sla,
  close_breach_pct,
  close_sla_status
FROM analytics.bigeye_v2_pm_issue_close_breach_pct_30d
ORDER BY close_breach_pct DESC NULLS LAST;

\echo ''
\echo '=== Bigeye V2 Phase 1 | PM Incident Impact Backlog ==='
SELECT
  issue_id,
  issue_status,
  dataset,
  age_hours,
  priority_score_numeric,
  impacted_objects,
  weighted_backlog_score,
  impact_status
FROM analytics.bigeye_v2_pm_incident_impact_backlog
ORDER BY weighted_backlog_score DESC NULLS LAST, age_hours DESC
LIMIT 50;

\echo ''
\echo '=== Bigeye V2 Phase 1 | Engineering Senior Scorecard ==='
SELECT
  churn_rate_pct,
  churn_status,
  standardized_monitor_pct,
  standardization_status,
  stale_monitor_pct,
  staleness_status
FROM analytics.bigeye_v2_engineering_senior_scorecard
ORDER BY churn_rate_pct DESC NULLS LAST;

\echo ''
\echo '=== Bigeye V2 Phase 1 | ES Monitor Change Churn ==='
SELECT
  active_metric_count,
  changed_metrics_30d,
  revision_events_30d,
  churn_rate_pct,
  avg_revisions_per_changed_metric,
  churn_status
FROM analytics.bigeye_v2_es_monitor_change_churn_30d
ORDER BY churn_rate_pct DESC NULLS LAST, revision_events_30d DESC;

\echo ''
\echo '=== Bigeye V2 Phase 1 | ES Standardized Monitor % ==='
SELECT
  total_metrics,
  standardized_metrics,
  standardized_monitor_pct,
  standardization_status
FROM analytics.bigeye_v2_es_standardized_monitor_pct
ORDER BY standardized_monitor_pct ASC NULLS LAST;

\echo ''
\echo '=== Bigeye V2 Phase 1 | ES Stale Monitor % ==='
SELECT
  total_metrics,
  stale_metrics,
  stale_monitor_pct,
  staleness_status
FROM analytics.bigeye_v2_es_stale_monitor_pct
ORDER BY stale_monitor_pct DESC NULLS LAST;

\echo ''
\echo '=== Bigeye V2 Phase 1 | ES Failure by Metric Category ==='
SELECT
  metric_category,
  total_runs,
  failed_runs,
  failure_rate_pct,
  failure_status
FROM analytics.bigeye_v2_es_failure_by_metric_category_30d
ORDER BY failure_rate_pct DESC NULLS LAST, failed_runs DESC
LIMIT 75;
