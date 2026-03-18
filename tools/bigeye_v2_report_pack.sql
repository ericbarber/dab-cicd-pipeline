\i /tools/bigeye_v2_phase1_report.sql

\echo ''
\echo '=== Bigeye V2 Phase 2 | System Admin Scorecard ==='
SELECT *
FROM analytics.bigeye_v2_system_admin_scorecard;

\echo ''
\echo '=== Bigeye V2 Phase 2 | SA Pipeline Success Rate 30D ==='
SELECT *
FROM analytics.bigeye_v2_sa_pipeline_success_rate_30d
ORDER BY pipeline_success_rate_pct ASC NULLS LAST, pipeline_name;

\echo ''
\echo '=== Bigeye V2 Phase 2 | SA Pipeline Failure Bursts 7D ==='
SELECT *
FROM analytics.bigeye_v2_sa_pipeline_failure_burst_count_7d
ORDER BY failure_burst_count_7d DESC NULLS LAST, total_failed_runs_7d DESC, pipeline_name;

\echo ''
\echo '=== Bigeye V2 Phase 2 | SA Operational Exception Queue ==='
SELECT
  exception_type,
  exception_key,
  subject_name,
  severity_score,
  evidence,
  status
FROM analytics.bigeye_v2_sa_operational_exception_queue
ORDER BY severity_score DESC NULLS LAST, exception_type, subject_name
LIMIT 100;

\echo ''
\echo '=== Bigeye V2 Phase 2 | System Engineer Scorecard ==='
SELECT *
FROM analytics.bigeye_v2_system_engineer_scorecard;

\echo ''
\echo '=== Bigeye V2 Phase 2 | SE Linked Column Coverage ==='
SELECT
  total_metrics,
  linked_metrics,
  linked_column_coverage_pct,
  linkage_status
FROM analytics.bigeye_v2_se_linked_column_coverage_pct
ORDER BY linked_column_coverage_pct ASC NULLS LAST;

\echo ''
\echo '=== Bigeye V2 Phase 2 | SE Repeat Failure Count 30D ==='
SELECT
  dataset,
  metric_id,
  metric_name,
  metric_run_failure_reason,
  failed_runs_30d,
  failed_days_30d,
  is_repeat_failure,
  last_failed_at,
  repeat_failure_status
FROM analytics.bigeye_v2_se_monitor_repeat_failure_count_30d
ORDER BY failed_runs_30d DESC NULLS LAST, failed_days_30d DESC, last_failed_at DESC NULLS LAST
LIMIT 100;

\echo ''
\echo '=== Bigeye V2 Phase 2 | SE Template Usage by Metric Type ==='
SELECT
  metric_type,
  total_metrics,
  templated_metrics,
  template_usage_pct,
  template_status
FROM analytics.bigeye_v2_se_template_usage_by_metric_type
ORDER BY template_usage_pct ASC NULLS LAST, metric_type;

\echo ''
\echo '=== Bigeye V2 Phase 2 | SE Threshold Configuration Mix ==='
SELECT
  metric_type,
  threshold_type,
  threshold_bound,
  threshold_sensitivity,
  metric_count,
  threshold_pattern_status
FROM analytics.bigeye_v2_se_threshold_configuration_mix
ORDER BY metric_count DESC NULLS LAST, metric_type
LIMIT 100;

\echo ''
\echo '=== Bigeye V2 Phase 2 | SE Profiled Unmonitored Field Count ==='
SELECT
  dataset,
  profiled_field_count,
  unmonitored_field_count,
  unmonitored_field_pct,
  opportunity_status
FROM analytics.bigeye_v2_se_profiled_unmonitored_field_count
ORDER BY unmonitored_field_pct DESC NULLS LAST, unmonitored_field_count DESC, dataset
LIMIT 100;
