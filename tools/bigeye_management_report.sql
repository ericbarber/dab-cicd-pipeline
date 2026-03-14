\pset pager off
\x off

\echo '=== Management: Monitoring Coverage by Workspace (Latest Month) ==='
WITH latest_month AS (
  SELECT MAX(metric_run_month) AS metric_run_month
  FROM analytics.bigeye_management_workspace_coverage
)
SELECT
  a.workspace_id,
  a.workspace_name,
  a.metric_run_month,
  a.cnt_metric_runs,
  a.cntd_metrics,
  a.cntd_datasets,
  a.cntd_billable_metric_runs,
  a.cntd_billable_datasets,
  a.billable_dataset_coverage_pct,
  a.billable_run_coverage_pct
FROM analytics.bigeye_management_workspace_coverage a
JOIN latest_month lm ON lm.metric_run_month = a.metric_run_month
ORDER BY a.cntd_datasets DESC;

\echo ''
\echo '=== Management: Coverage Trend (Last 12 Months) ==='
SELECT
  metric_run_month,
  SUM(cnt_metric_runs) AS cnt_metric_runs,
  SUM(cntd_metrics) AS cntd_metrics,
  SUM(cntd_datasets) AS cntd_datasets,
  SUM(cntd_billable_metric_runs) AS cntd_billable_metric_runs,
  SUM(cntd_billable_datasets) AS cntd_billable_datasets
FROM analytics.bigeye_management_coverage_trend
GROUP BY metric_run_month
ORDER BY metric_run_month DESC
LIMIT 12;

\echo ''
\echo '=== Management: Billable Dataset Ranking (Latest Month) ==='
WITH latest_month AS (
  SELECT MAX(metric_run_month) AS metric_run_month
  FROM analytics.bigeye_management_billable_dataset_rank
)
SELECT
  workspace,
  dataset,
  metric_runs,
  rows_scanned,
  rows_matched
FROM analytics.bigeye_management_billable_dataset_rank
WHERE metric_run_month = (SELECT metric_run_month FROM latest_month)
ORDER BY metric_runs DESC, rows_scanned DESC
LIMIT 30;

\echo ''
\echo '=== Management: Workspace Monitoring Health Score (Latest Month) ==='
SELECT
  workspace_id,
  workspace_name,
  metric_run_month,
  cnt_metric_runs,
  cntd_datasets,
  cntd_billable_datasets,
  billable_dataset_coverage_pct,
  billable_run_coverage_pct,
  monitoring_health_score
FROM analytics.bigeye_management_workspace_health
ORDER BY monitoring_health_score DESC, cnt_metric_runs DESC;

\echo ''
\echo '=== Management: Monitoring Footprint by Workspace/Source ==='
SELECT
  workspace,
  source,
  schema_name,
  datasets_monitored,
  metrics_monitored,
  metrics_deployed,
  metrics_muted
FROM analytics.bigeye_management_monitoring_footprint
ORDER BY metrics_monitored DESC, datasets_monitored DESC
LIMIT 40;

\echo ''
\echo '=== Management: Health Trend (Monthly) ==='
SELECT
  metric_run_month_date,
  monitoring_health_score,
  cnt_metric_runs,
  cntd_datasets,
  cntd_billable_metric_runs,
  cntd_billable_datasets
FROM analytics.bigeye_management_health_trend_monthly
ORDER BY metric_run_month_date DESC
LIMIT 24;
