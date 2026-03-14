\pset pager off
\x off

\echo '=== Governance: Metric Ownership and Mute Posture ==='
SELECT
  workspace,
  metric_created_by_id,
  metrics_owned,
  muted_metrics,
  deleted_metrics,
  muted_pct
FROM analytics.bigeye_governance_metric_ownership
ORDER BY muted_pct DESC NULLS LAST, metrics_owned DESC
LIMIT 40;

\echo ''
\echo '=== Governance: Collection Coverage ==='
SELECT
  workspace_id,
  collection_name,
  metrics_in_collection
FROM analytics.bigeye_governance_collection_coverage
ORDER BY metrics_in_collection DESC, collection_name
LIMIT 50;

\echo ''
\echo '=== Governance: RCT Column Utilization Profile ==='
SELECT
  rct_column,
  metric_count
FROM analytics.bigeye_governance_rct_column_profile
ORDER BY metric_count DESC, rct_column
LIMIT 100;
