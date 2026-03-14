\pset pager off
\x off

\echo '=== KPI Validation: Asset Freshness (Hours Since Load) ==='
SELECT
  object_name,
  latest_loaded_at,
  ROUND(EXTRACT(EPOCH FROM (NOW() - latest_loaded_at)) / 3600.0, 2) AS hours_since_load,
  CASE
    WHEN latest_loaded_at IS NULL THEN 'FAIL'
    WHEN NOW() - latest_loaded_at > INTERVAL '24 hours' THEN 'WARN'
    ELSE 'PASS'
  END AS freshness_status
FROM analytics.bigeye_data_freshness
ORDER BY hours_since_load DESC NULLS LAST;

\echo ''
\echo '=== KPI Validation: Pass Rate Floor (Last 30 Days) ==='
SELECT
  run_day,
  pass_rate_pct,
  CASE
    WHEN pass_rate_pct < 98 THEN 'WARN'
    ELSE 'PASS'
  END AS status
FROM analytics.bigeye_engineering_pass_rate_trend_30d
ORDER BY run_day DESC
LIMIT 30;

\echo ''
\echo '=== KPI Validation: Coverage Bounds (Latest 12 Months) ==='
SELECT
  metric_run_month_date,
  billable_run_coverage_pct,
  billable_dataset_coverage_pct,
  CASE
    WHEN billable_run_coverage_pct < 0 OR billable_run_coverage_pct > 100 THEN 'FAIL'
    WHEN billable_dataset_coverage_pct < 0 OR billable_dataset_coverage_pct > 100 THEN 'FAIL'
    ELSE 'PASS'
  END AS bounds_status
FROM analytics.bigeye_management_coverage_trend_monthly
ORDER BY metric_run_month_date DESC
LIMIT 12;

\echo ''
\echo '=== KPI Validation: Ownership Mute Risk ==='
SELECT
  workspace,
  metric_created_by_id,
  metrics_owned,
  muted_pct,
  CASE
    WHEN muted_pct > 30 THEN 'WARN'
    ELSE 'PASS'
  END AS mute_risk
FROM analytics.bigeye_governance_metric_ownership
ORDER BY muted_pct DESC NULLS LAST, metrics_owned DESC
LIMIT 50;

\echo ''
\echo '=== KPI Validation: Duplicate Key Checks ==='
\echo 'fact_metric_run metric_run_id duplicates'
SELECT metric_run_id, COUNT(*) AS cnt
FROM bigeye.fact_metric_run
GROUP BY metric_run_id
HAVING COUNT(*) > 1
LIMIT 20;

\echo ''
\echo 'dim_metric metric_id duplicates'
SELECT metric_id, COUNT(*) AS cnt
FROM bigeye.dim_metric
GROUP BY metric_id
HAVING COUNT(*) > 1
LIMIT 20;

\echo ''
\echo '=== KPI Validation: PM Backlog Flow (30D) ==='
SELECT
  issue_day,
  issues_created,
  issues_closed,
  net_backlog_delta,
  CASE
    WHEN issues_created < 0 OR issues_closed < 0 THEN 'FAIL'
    ELSE 'PASS'
  END AS status
FROM analytics.bigeye_pm_backlog_flow_30d
ORDER BY issue_day DESC
LIMIT 30;

\echo ''
\echo '=== KPI Validation: PM Ack Breach Bounds (7D) ==='
SELECT
  issue_day,
  new_issues,
  ack_breach_pct,
  CASE
    WHEN ack_breach_pct < 0 OR ack_breach_pct > 100 THEN 'FAIL'
    ELSE 'PASS'
  END AS status
FROM analytics.bigeye_pm_issue_ack_breach_7d
ORDER BY issue_day DESC;

\echo ''
\echo '=== KPI Validation: SA Pipeline Success Rate (30D) ==='
SELECT
  run_day,
  pipeline_name,
  total_runs,
  pipeline_success_rate_pct,
  CASE
    WHEN pipeline_success_rate_pct < 0 OR pipeline_success_rate_pct > 100 THEN 'FAIL'
    ELSE 'PASS'
  END AS status
FROM analytics.bigeye_sa_pipeline_success_rate_30d
ORDER BY run_day DESC, pipeline_name;

\echo ''
\echo '=== KPI Validation: IT Workspace Risk Index ==='
SELECT
  workspace,
  workspace_risk_index,
  failure_rate_pct,
  stale_metric_pct,
  muted_metric_pct,
  CASE
    WHEN workspace_risk_index < 0 OR workspace_risk_index > 100 THEN 'FAIL'
    ELSE 'PASS'
  END AS status
FROM analytics.bigeye_it_workspace_risk_index
ORDER BY workspace_risk_index DESC NULLS LAST;

\echo ''
\echo '=== KPI Validation: ES Monitor Change Churn (30D) ==='
SELECT
  workspace,
  dataset,
  metric_id,
  revision_events_30d,
  CASE
    WHEN revision_events_30d < 0 THEN 'FAIL'
    ELSE 'PASS'
  END AS status
FROM analytics.bigeye_es_monitor_change_churn_30d
ORDER BY revision_events_30d DESC, last_revision_at DESC NULLS LAST
LIMIT 50;

\echo ''
\echo '=== KPI Validation: SE Repeat Failure Count (30D) ==='
SELECT
  workspace,
  dataset,
  metric_id,
  metric_run_failure_reason,
  failed_runs_30d,
  is_repeat_failure,
  CASE
    WHEN failed_runs_30d < 0 THEN 'FAIL'
    ELSE 'PASS'
  END AS status
FROM analytics.bigeye_se_monitor_repeat_failure_30d
ORDER BY failed_runs_30d DESC, last_failed_at DESC NULLS LAST
LIMIT 50;
