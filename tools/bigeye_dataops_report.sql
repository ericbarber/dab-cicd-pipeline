\pset pager off
\x off

\echo '=== Data Ops: Source Freshness by Bigeye Object ==='
SELECT
  object_name,
  latest_loaded_at,
  ROUND(EXTRACT(EPOCH FROM (NOW() - latest_loaded_at)) / 3600.0, 2) AS hours_since_load
FROM analytics.bigeye_data_freshness
ORDER BY latest_loaded_at ASC NULLS FIRST, object_name;

\echo ''
\echo '=== Data Ops: Daily Monitoring Volume (Last 30 Days) ==='
SELECT
  run_day,
  metric_runs,
  distinct_metrics,
  distinct_workspaces,
  rows_scanned,
  rows_matched
FROM analytics.bigeye_data_daily_volume_30d
ORDER BY run_day DESC;

\echo ''
\echo '=== Data Ops: Pipeline Run Audit (Last 20 Bigeye Runs) ==='
SELECT
  pipeline_name,
  status,
  started_at,
  finished_at,
  rows_in_batch,
  rows_in_target,
  error_message
FROM analytics.pipeline_runs
WHERE pipeline_name LIKE 'bigeye%'
ORDER BY started_at DESC
LIMIT 20;

\echo ''
\echo '=== Data Ops: Pipeline Status Trend (Last 30 Days) ==='
SELECT
  run_day,
  status,
  runs,
  rows_in_batch,
  rows_in_target
FROM analytics.bigeye_dataops_pipeline_status_trend_30d
ORDER BY run_day DESC, status;
