\pset pager off
\x off

\echo '=== Phase 1: PM Backlog Flow (30D) ==='
SELECT
  issue_day,
  issues_created,
  issues_closed,
  net_backlog_delta,
  net_backlog_delta_rolling_30d
FROM analytics.bigeye_pm_backlog_flow_30d
ORDER BY issue_day DESC
LIMIT 30;

\echo ''
\echo '=== Phase 1: PM Issue Ack Breach (7D) ==='
SELECT
  issue_day,
  new_issues,
  issues_acked_within_sla,
  issues_not_acked_within_sla,
  ack_breach_pct
FROM analytics.bigeye_pm_issue_ack_breach_7d
ORDER BY issue_day DESC;

\echo ''
\echo '=== Phase 1: SA Pipeline Success Rate (30D) ==='
SELECT
  run_day,
  pipeline_name,
  total_runs,
  successful_runs,
  non_successful_runs,
  pipeline_success_rate_pct
FROM analytics.bigeye_sa_pipeline_success_rate_30d
ORDER BY run_day DESC, pipeline_name;

\echo ''
\echo '=== Phase 1: IT Workspace Risk Index ==='
SELECT
  workspace,
  workspace_risk_index,
  failure_rate_pct,
  stale_metric_pct,
  muted_metric_pct,
  open_incident_count,
  impacted_objects_total
FROM analytics.bigeye_it_workspace_risk_index
ORDER BY workspace_risk_index DESC NULLS LAST, workspace
LIMIT 50;

\echo ''
\echo '=== Phase 1: ES Monitor Change Churn (30D) ==='
SELECT
  workspace,
  dataset,
  metric_id,
  metric_name,
  revision_events_30d,
  revision_type_count,
  last_revision_at
FROM analytics.bigeye_es_monitor_change_churn_30d
ORDER BY revision_events_30d DESC, last_revision_at DESC NULLS LAST
LIMIT 50;

\echo ''
\echo '=== Phase 1: SE Monitor Repeat Failure (30D) ==='
SELECT
  workspace,
  dataset,
  metric_id,
  metric_name,
  metric_run_failure_reason,
  failed_runs_30d,
  failed_days_30d,
  is_repeat_failure,
  last_failed_at
FROM analytics.bigeye_se_monitor_repeat_failure_30d
ORDER BY failed_runs_30d DESC, failed_days_30d DESC, last_failed_at DESC NULLS LAST
LIMIT 50;
