\pset pager off
\x off

\echo '=== Watermark Progression ==='
SELECT
  pipeline_name,
  watermark_value,
  updated_at
FROM analytics.pipeline_watermarks
ORDER BY updated_at DESC;

\echo ''
\echo '=== Run Outcomes (Last 30 Days) ==='
SELECT
  status,
  COUNT(*) AS run_count,
  MIN(started_at) AS first_seen,
  MAX(finished_at) AS last_seen
FROM analytics.pipeline_runs
WHERE started_at >= NOW() - INTERVAL '30 days'
GROUP BY status
ORDER BY status;

\echo ''
\echo '=== Recent Runs ==='
SELECT
  pipeline_name,
  status,
  started_at,
  finished_at,
  window_start,
  window_end,
  rows_in_batch,
  rows_in_target,
  COALESCE(LEFT(error_message, 120), '') AS error_excerpt
FROM analytics.pipeline_runs
ORDER BY started_at DESC
LIMIT 15;

\echo ''
\echo '=== Duplicate Business Key Check ==='
WITH dupes AS (
  SELECT
    metric_date,
    region,
    channel,
    entity,
    COUNT(*) AS duplicate_rows
  FROM analytics.fact_entity_events
  GROUP BY metric_date, region, channel, entity
  HAVING COUNT(*) > 1
)
SELECT
  COUNT(*) AS duplicate_key_groups,
  COALESCE(SUM(duplicate_rows), 0) AS rows_in_duplicate_groups
FROM dupes;

\echo ''
\echo '=== Pipeline Table Row Counts ==='
SELECT 'analytics.pipeline_watermarks' AS table_name, COUNT(*) AS rows FROM analytics.pipeline_watermarks
UNION ALL
SELECT 'analytics.pipeline_runs' AS table_name, COUNT(*) AS rows FROM analytics.pipeline_runs
UNION ALL
SELECT 'analytics.fact_entity_events' AS table_name, COUNT(*) AS rows FROM analytics.fact_entity_events
UNION ALL
SELECT 'analytics.connector_events' AS table_name, COUNT(*) AS rows FROM analytics.connector_events
ORDER BY table_name;
