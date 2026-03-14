# Bigeye Report Opportunity Catalog

- Generated At (UTC): `2026-03-11T19:50:35.237118+00:00`
- Postgres Host: `localhost`
- Database: `pipeline`

## Executive Summary

- Assets Profiled: `33`
- Assets with Rows: `33`
- Total Rows: `3749114`
- Relationship Edges: `104`
- Report Opportunities: `6`
- High Priority Opportunities: `4`

## Asset Inventory

| Asset | Type | Rows | ID Keys | Time Columns |
|---|---|---:|---|---|
| `analytics.bigeye_data_daily_volume_30d` | VIEW | 31 | n/a | run_day |
| `analytics.bigeye_data_freshness` | VIEW | 8 | n/a | latest_loaded_at |
| `analytics.bigeye_engineering_daily_status` | VIEW | 94 | n/a | run_day |
| `analytics.bigeye_engineering_dataset_failure` | VIEW | 1262 | n/a | n/a |
| `analytics.bigeye_engineering_delta_reliability_30d` | VIEW | 1 | n/a | last_run_at |
| `analytics.bigeye_engineering_issue_age` | VIEW | 5 | n/a | n/a |
| `analytics.bigeye_engineering_metric_staleness` | VIEW | 30283 | metric_id | last_run_at |
| `analytics.bigeye_engineering_open_issues` | VIEW | 5 | n/a | n/a |
| `analytics.bigeye_engineering_pass_rate_trend_30d` | VIEW | 31 | n/a | run_day |
| `analytics.bigeye_engineering_workspace_reliability_30d` | VIEW | 1 | n/a | n/a |
| `analytics.bigeye_governance_collection_coverage` | VIEW | 6 | workspace_id | n/a |
| `analytics.bigeye_governance_metric_ownership` | VIEW | 7 | metric_created_by_id | n/a |
| `analytics.bigeye_management_billable_dataset_rank` | VIEW | 1249 | n/a | metric_run_month |
| `analytics.bigeye_management_coverage_trend` | VIEW | 10 | n/a | metric_run_month |
| `analytics.bigeye_management_coverage_trend_monthly` | VIEW | 10 | n/a | metric_run_month_date |
| `analytics.bigeye_management_monitoring_footprint` | VIEW | 161 | n/a | n/a |
| `analytics.bigeye_management_workspace_coverage` | VIEW | 1 | workspace_id | metric_run_month |
| `analytics.bigeye_management_workspace_health` | VIEW | 1 | workspace_id | metric_run_month |
| `analytics.pipeline_runs` | BASE TABLE | 9 | run_id | started_at, finished_at |
| `bigeye.agg_workspace_monthly` | BASE TABLE | 10 | workspace_id | metric_run_month, _loaded_at_ts |
| `bigeye.dim_collection` | BASE TABLE | 6 | workspace_id, collection_id | _loaded_at_ts |
| `bigeye.dim_delta` | BASE TABLE | 0 | delta_id | last_run_at, _loaded_at_ts |
| `bigeye.dim_issue` | BASE TABLE | 8706 | workspace_id, metric_id, issue_id | issue_created_at, issue_closed_at, _loaded_at_ts |
| `bigeye.dim_linked_columns` | BASE TABLE | 0 | metric_id, column_id | created_at, updated_at, deleted_at, _loaded_at_ts |
| `bigeye.dim_metric` | BASE TABLE | 30283 | workspace_id, source_id, schema_id, dataset_id, metric_id, custom_rule_id, metric_template_id, metric_created_by_id, metric_updated_by_id, metric_delted_by_id, metric_owner_id | metric_created_at, metric_first_run_at, metric_updated_at, metric_deleted_at |
| `bigeye.dim_template` | BASE TABLE | 13 | template_id, source_id, workspace_id | template_created_at, template_updated_at, template_deleted_at, _loaded_at_ts |
| `bigeye.fact_collection_metric` | BASE TABLE | 18874 | workspace_id, collection_id, metric_id | _loaded_at_ts |
| `bigeye.fact_column_profile` | BASE TABLE | 2180 | column_profile_id, column_profile_created_by_id, table_profile_id, dataset_field_id, dataset_id, schema_id, source_id, workspace_id | column_profile_created_at, table_profile_run_at, _loaded_at_ts |
| `bigeye.fact_delta_run` | BASE TABLE | 58128 | delta_metric_run_id, delta_id | delta_metric_run_at, _loaded_at_ts |
| `bigeye.fact_metric_revision_history` | BASE TABLE | 64076 | metric_id, rev_id, revised_by_user_id, custom_rule_id, created_by_id, updated_by_id, deleted_by_id, dataset_id, source_id, workspace_id | created_at, updated_at, deleted_at, _loaded_at_ts |
| `bigeye.fact_metric_run` | BASE TABLE | 3533567 | workspace_id, source_id, schema_id, dataset_id, metric_id, metric_event_id, metric_run_id, issue_id | metric_run_at, _loaded_at_ts |
| `bigeye.fact_table_profile` | BASE TABLE | 95 | table_profile_id, table_profile_created_by_id, dataset_id, schema_id, source_id, workspace_id | table_profile_run_at, table_profile_created_at, _loaded_at_ts |
| `bigeye.fact_workspace_access` | BASE TABLE | 1 | workspace_id, group_id, role_id, granted_by_id | granted_at, _loaded_at_ts |

## Relationship Map

| Left | Right | Shared Keys | Strength |
|---|---|---|---:|
| `bigeye.dim_metric` | `bigeye.fact_metric_revision_history` | custom_rule_id, dataset_id, metric_id, source_id, workspace_id | 5 |
| `bigeye.dim_metric` | `bigeye.fact_metric_run` | dataset_id, metric_id, schema_id, source_id, workspace_id | 5 |
| `bigeye.fact_column_profile` | `bigeye.fact_table_profile` | dataset_id, schema_id, source_id, table_profile_id, workspace_id | 5 |
| `bigeye.dim_metric` | `bigeye.fact_column_profile` | dataset_id, schema_id, source_id, workspace_id | 4 |
| `bigeye.dim_metric` | `bigeye.fact_table_profile` | dataset_id, schema_id, source_id, workspace_id | 4 |
| `bigeye.fact_column_profile` | `bigeye.fact_metric_run` | dataset_id, schema_id, source_id, workspace_id | 4 |
| `bigeye.fact_metric_revision_history` | `bigeye.fact_metric_run` | dataset_id, metric_id, source_id, workspace_id | 4 |
| `bigeye.fact_metric_run` | `bigeye.fact_table_profile` | dataset_id, schema_id, source_id, workspace_id | 4 |
| `bigeye.dim_issue` | `bigeye.fact_metric_run` | issue_id, metric_id, workspace_id | 3 |
| `bigeye.fact_column_profile` | `bigeye.fact_metric_revision_history` | dataset_id, source_id, workspace_id | 3 |
| `bigeye.fact_metric_revision_history` | `bigeye.fact_table_profile` | dataset_id, source_id, workspace_id | 3 |
| `bigeye.dim_collection` | `bigeye.fact_collection_metric` | collection_id, workspace_id | 2 |
| `bigeye.dim_issue` | `bigeye.dim_metric` | metric_id, workspace_id | 2 |
| `bigeye.dim_issue` | `bigeye.fact_collection_metric` | metric_id, workspace_id | 2 |
| `bigeye.dim_issue` | `bigeye.fact_metric_revision_history` | metric_id, workspace_id | 2 |
| `bigeye.dim_metric` | `bigeye.dim_template` | source_id, workspace_id | 2 |
| `bigeye.dim_metric` | `bigeye.fact_collection_metric` | metric_id, workspace_id | 2 |
| `bigeye.dim_template` | `bigeye.fact_column_profile` | source_id, workspace_id | 2 |
| `bigeye.dim_template` | `bigeye.fact_metric_revision_history` | source_id, workspace_id | 2 |
| `bigeye.dim_template` | `bigeye.fact_metric_run` | source_id, workspace_id | 2 |
| `bigeye.dim_template` | `bigeye.fact_table_profile` | source_id, workspace_id | 2 |
| `bigeye.fact_collection_metric` | `bigeye.fact_metric_revision_history` | metric_id, workspace_id | 2 |
| `bigeye.fact_collection_metric` | `bigeye.fact_metric_run` | metric_id, workspace_id | 2 |
| `analytics.bigeye_engineering_metric_staleness` | `bigeye.dim_issue` | metric_id | 1 |
| `analytics.bigeye_engineering_metric_staleness` | `bigeye.dim_linked_columns` | metric_id | 1 |
| `analytics.bigeye_engineering_metric_staleness` | `bigeye.dim_metric` | metric_id | 1 |
| `analytics.bigeye_engineering_metric_staleness` | `bigeye.fact_collection_metric` | metric_id | 1 |
| `analytics.bigeye_engineering_metric_staleness` | `bigeye.fact_metric_revision_history` | metric_id | 1 |
| `analytics.bigeye_engineering_metric_staleness` | `bigeye.fact_metric_run` | metric_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `analytics.bigeye_management_workspace_coverage` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `analytics.bigeye_management_workspace_health` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `bigeye.agg_workspace_monthly` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `bigeye.dim_collection` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `bigeye.dim_issue` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `bigeye.dim_metric` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `bigeye.dim_template` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `bigeye.fact_collection_metric` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `bigeye.fact_column_profile` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `bigeye.fact_metric_revision_history` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `bigeye.fact_metric_run` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `bigeye.fact_table_profile` | workspace_id | 1 |
| `analytics.bigeye_governance_collection_coverage` | `bigeye.fact_workspace_access` | workspace_id | 1 |
| `analytics.bigeye_governance_metric_ownership` | `bigeye.dim_metric` | metric_created_by_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `analytics.bigeye_management_workspace_health` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `bigeye.agg_workspace_monthly` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `bigeye.dim_collection` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `bigeye.dim_issue` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `bigeye.dim_metric` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `bigeye.dim_template` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `bigeye.fact_collection_metric` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `bigeye.fact_column_profile` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `bigeye.fact_metric_revision_history` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `bigeye.fact_metric_run` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `bigeye.fact_table_profile` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_coverage` | `bigeye.fact_workspace_access` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_health` | `bigeye.agg_workspace_monthly` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_health` | `bigeye.dim_collection` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_health` | `bigeye.dim_issue` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_health` | `bigeye.dim_metric` | workspace_id | 1 |
| `analytics.bigeye_management_workspace_health` | `bigeye.dim_template` | workspace_id | 1 |

## Opportunity Matrix

| Report | Audience | Readiness | Freshness | Priority | Primary Assets | Missing Assets | Suggested Visuals |
|---|---|---:|---:|---:|---|---|---|
| DataOps Freshness and Throughput | DataOps | 100.0% | 100.0% | 5.0 | `analytics.bigeye_data_freshness`; `analytics.bigeye_data_daily_volume_30d`; `analytics.pipeline_runs` | n/a | freshness lollipop; timeseries line; status distribution |
| Management Coverage Performance | Leadership | 100.0% | 100.0% | 5.0 | `analytics.bigeye_management_workspace_health`; `analytics.bigeye_management_coverage_trend_monthly` | n/a | timeseries line; kpi cards; heatmap by workspace |
| Engineering Reliability Trend | Data Engineering | 100.0% | 50.0% | 3.75 | `analytics.bigeye_engineering_pass_rate_trend_30d`; `analytics.bigeye_engineering_dataset_failure` | n/a | timeseries line; ranked bar; detail table |
| Profile Coverage Expansion | Data Platform | 100.0% | 100.0% | 3.0 | `bigeye.fact_column_profile`; `bigeye.fact_table_profile`; `bigeye.fact_metric_revision_history`; `bigeye.fact_workspace_access` | n/a | coverage funnel; change timeline; adoption treemap |
| Governance Ownership and Mute Risk | Governance | 100.0% | 0.0% | 2.0 | `analytics.bigeye_governance_metric_ownership`; `analytics.bigeye_governance_collection_coverage` | n/a | bar by owner; scatter muted_pct vs metrics_owned; table drilldown |
| Issue Pressure and Aging | Data Engineering | 100.0% | 0.0% | 2.0 | `analytics.bigeye_engineering_open_issues`; `analytics.bigeye_engineering_issue_age` | n/a | stacked bar; aging trend; owner backlog table |

## Next Build Queue

1. `DataOps Freshness and Throughput` (priority `5.0`)
   - Question: Are ingest and monitoring pipelines fresh and scaling predictably?
   - Owner: Platform Reliability
2. `Management Coverage Performance` (priority `5.0`)
   - Question: How is billable monitoring coverage trending across workspaces?
   - Owner: Data Platform
3. `Engineering Reliability Trend` (priority `3.75`)
   - Question: Are monitoring runs healthy day over day and where are failures concentrated?
   - Owner: Monitoring Operations
