\pset pager off
\x off

\echo '=== Engineering: Metric Run Reliability (Last 14 Days) ==='
SELECT
  run_day,
  run_status,
  runs
FROM analytics.bigeye_engineering_daily_status
ORDER BY 1 DESC, 2;

\echo ''
\echo '=== Engineering: Top Datasets by Failure Rate (Last 30 Days, min 20 runs) ==='
WITH r AS (
  SELECT
    workspace,
    dataset,
    total_runs,
    failed_runs,
    failure_rate_pct
  FROM analytics.bigeye_engineering_dataset_failure
)
SELECT
  workspace,
  dataset,
  total_runs,
  failed_runs,
  failure_rate_pct
FROM r
ORDER BY failure_rate_pct DESC, failed_runs DESC
LIMIT 25;

\echo ''
\echo '=== Engineering: Open High-Priority Issues ==='
SELECT
  issue_status,
  issues,
  avg_priority
FROM analytics.bigeye_engineering_open_issues
ORDER BY issues DESC;

\echo ''
\echo '=== Engineering: Workspace Reliability (Last 30 Days) ==='
SELECT
  workspace,
  total_runs,
  passed_runs,
  failed_runs,
  pass_rate_pct,
  failure_rate_pct,
  p95_rows_scanned
FROM analytics.bigeye_engineering_workspace_reliability_30d
ORDER BY failure_rate_pct DESC NULLS LAST, total_runs DESC
LIMIT 30;

\echo ''
\echo '=== Engineering: Metric Staleness Backlog ==='
SELECT
  staleness_bucket,
  COUNT(*) AS metrics
FROM analytics.bigeye_engineering_metric_staleness
GROUP BY staleness_bucket
ORDER BY metrics DESC;

\echo ''
\echo '=== Engineering: Open Issue Aging ==='
SELECT
  issue_status,
  issues,
  avg_age_hours,
  max_age_hours
FROM analytics.bigeye_engineering_issue_age
ORDER BY avg_age_hours DESC NULLS LAST, issues DESC;

\echo ''
\echo '=== Engineering: Issue Backlog Trend (Last 30 Days) ==='
SELECT
  issue_day,
  issue_status,
  SUM(issues_created) AS issues_created
FROM analytics.bigeye_engineering_issue_backlog_trend_30d
GROUP BY issue_day, issue_status
ORDER BY issue_day DESC, issue_status;

\echo ''
\echo '=== Engineering: Failure Reason Trend (Last 30 Days) ==='
SELECT
  run_day,
  metric_run_failure_reason,
  failed_runs
FROM analytics.bigeye_engineering_failure_reason_trend_30d
ORDER BY run_day DESC, failed_runs DESC;

\echo ''
\echo '=== Engineering: Metric Run Volume per Minute (Last 24 Hours) ==='
SELECT
  run_minute,
  metric_runs
FROM analytics.bigeye_engineering_run_volume_minute_24h
ORDER BY run_minute DESC;

\echo ''
\echo '=== Engineering: Delta Check Failures (Last 30 Days) ==='
SELECT
  delta_name,
  runs,
  total_metrics_evaluated,
  failed_metrics_total,
  failed_metric_rate_pct,
  last_run_at
FROM analytics.bigeye_engineering_delta_reliability_30d
ORDER BY failed_metrics_total DESC, runs DESC
LIMIT 25;
