# Bigeye Report Metric Catalog

## Purpose
This document defines the metrics used in Bigeye reporting, including formulas and source field lineage from the Snowflake share ingestion model.

## Conventions
- `source_view`: Analytics view used by reports/charts.
- `lineage_fields`: Base table fields used to compute the metric.
- `grain`: Lowest grain at which the metric is produced.
- Percent metrics are in the range `0-100` unless noted.

## Engineering Metrics

### eng_daily_runs
- Display name: Engineering Daily Runs
- Source view: `analytics.bigeye_engineering_daily_status`
- Formula: `SUM(runs)`
- Grain: `run_day, run_status`
- Lineage fields:
  - `bigeye.fact_metric_run.metric_run_at`
  - `bigeye.fact_metric_run.metric_run_status`

### eng_pass_rate_pct_30d
- Display name: Engineering Pass Rate % (30D)
- Source view: `analytics.bigeye_engineering_pass_rate_trend_30d`
- Formula: `passed_runs / total_runs * 100`
- Grain: `run_day`
- Lineage fields:
  - `bigeye.fact_metric_run.metric_run_at`
  - `bigeye.fact_metric_run.metric_run_status`

### eng_failed_runs_by_reason_30d
- Display name: Failed Runs by Reason (30D)
- Source view: `analytics.bigeye_engineering_failure_reason_trend_30d`
- Formula: `COUNT(*)` for failed/error statuses, grouped by reason/day
- Grain: `run_day, metric_run_failure_reason`
- Lineage fields:
  - `bigeye.fact_metric_run.metric_run_at`
  - `bigeye.fact_metric_run.metric_run_status`
  - `bigeye.fact_metric_run.metric_run_failure_reason`

### eng_metric_runs_per_minute_24h
- Display name: Metric Runs per Minute (24H)
- Source view: `analytics.bigeye_engineering_run_volume_minute_24h`
- Formula: `COUNT(*)` grouped by minute
- Grain: `run_minute`
- Lineage fields:
  - `bigeye.fact_metric_run.metric_run_at`

### eng_dataset_failure_rate_pct_30d
- Display name: Dataset Failure Rate % (30D)
- Source view: `analytics.bigeye_engineering_dataset_failure`
- Formula: `failed_runs / total_runs * 100` (min run threshold applied in view)
- Grain: `workspace, dataset`
- Lineage fields:
  - `bigeye.fact_metric_run.metric_id`
  - `bigeye.fact_metric_run.metric_run_status`
  - `bigeye.fact_metric_run.metric_run_at`
  - `bigeye.dim_metric.metric_id`
  - `bigeye.dim_metric.workspace_name`
  - `bigeye.dim_metric.dataset_name`

### eng_open_issues
- Display name: Open Issues
- Source view: `analytics.bigeye_engineering_open_issues`
- Formula: `COUNT(*)` for non-closed statuses
- Grain: `issue_status`
- Lineage fields:
  - `bigeye.dim_issue.issue_current_status`

### eng_avg_issue_priority
- Display name: Average Issue Priority
- Source view: `analytics.bigeye_engineering_open_issues`
- Formula: `AVG(issue_priority_score)` for non-closed statuses
- Grain: `issue_status`
- Lineage fields:
  - `bigeye.dim_issue.issue_current_status`
  - `bigeye.dim_issue.issue_priority_score`

### eng_workspace_failure_rate_pct_30d
- Display name: Workspace Failure Rate % (30D)
- Source view: `analytics.bigeye_engineering_workspace_reliability_30d`
- Formula: `failed_runs / total_runs * 100`
- Grain: `workspace`
- Lineage fields:
  - `bigeye.fact_metric_run.metric_run_status`
  - `bigeye.fact_metric_run.metric_run_at`
  - `bigeye.dim_metric.workspace_name`

### eng_workspace_p95_rows_scanned_30d
- Display name: Workspace P95 Rows Scanned (30D)
- Source view: `analytics.bigeye_engineering_workspace_reliability_30d`
- Formula: `percentile_cont(0.95) within group (rows_scanned)`
- Grain: `workspace`
- Lineage fields:
  - `bigeye.fact_metric_run.rows_scanned`
  - `bigeye.fact_metric_run.metric_run_at`
  - `bigeye.dim_metric.workspace_name`

### eng_metric_staleness_bucket_count
- Display name: Metric Staleness Backlog
- Source view: `analytics.bigeye_engineering_metric_staleness`
- Formula: `COUNT(*)` by staleness bucket
- Grain: `staleness_bucket`
- Lineage fields:
  - `bigeye.dim_metric.metric_id`
  - `bigeye.dim_metric.metric_name`
  - `bigeye.fact_metric_run.metric_id`
  - `bigeye.fact_metric_run.metric_run_at`

### eng_issue_age_hours
- Display name: Issue Age Hours
- Source view: `analytics.bigeye_engineering_issue_age`
- Formula: `NOW() - issue_created_at` in hours (avg/max)
- Grain: `issue_status`
- Lineage fields:
  - `bigeye.dim_issue.issue_current_status`
  - `bigeye.dim_issue.issue_created_at`

### eng_issue_backlog_created_30d
- Display name: Issue Backlog Created (30D)
- Source view: `analytics.bigeye_engineering_issue_backlog_trend_30d`
- Formula: `COUNT(*)` issues created per day/status
- Grain: `issue_day, issue_status`
- Lineage fields:
  - `bigeye.dim_issue.issue_created_at`
  - `bigeye.dim_issue.issue_current_status`

### eng_delta_failed_metric_rate_pct_30d
- Display name: Delta Failed Metric Rate % (30D)
- Source view: `analytics.bigeye_engineering_delta_reliability_30d`
- Formula: `SUM(failed_metric_count) / SUM(total_metric_count) * 100`
- Grain: `delta_name`
- Lineage fields:
  - `bigeye.fact_delta_run.delta_name`
  - `bigeye.fact_delta_run.delta_metric_run_at`
  - `bigeye.fact_delta_run.failed_metric_count`
  - `bigeye.fact_delta_run.total_metric_count`

## Management Metrics

### mgmt_billable_run_coverage_pct
- Display name: Billable Run Coverage %
- Source view: `analytics.bigeye_management_workspace_coverage`
- Formula: `cntd_billable_metric_runs / cnt_metric_runs * 100`
- Grain: `workspace_id, metric_run_month`
- Lineage fields:
  - `bigeye.agg_workspace_monthly.workspace_id`
  - `bigeye.agg_workspace_monthly.metric_run_month`
  - `bigeye.agg_workspace_monthly.cnt_metric_runs`
  - `bigeye.agg_workspace_monthly.cntd_billable_metric_runs or cnt_billable_metric_runs`

### mgmt_billable_dataset_coverage_pct
- Display name: Billable Dataset Coverage %
- Source view: `analytics.bigeye_management_workspace_coverage`
- Formula: `cntd_billable_datasets / cntd_datasets * 100`
- Grain: `workspace_id, metric_run_month`
- Lineage fields:
  - `bigeye.agg_workspace_monthly.cntd_datasets`
  - `bigeye.agg_workspace_monthly.cntd_billable_datasets or cnt_billable_datasets`

### mgmt_monitoring_health_score
- Display name: Monitoring Health Score
- Source view: `analytics.bigeye_management_workspace_health`
- Formula: `(billable_dataset_coverage_pct*0.45) + (billable_run_coverage_pct*0.45) + (scaled_run_volume*0.10)`
- Grain: `workspace_id, metric_run_month`
- Lineage fields:
  - `bigeye.agg_workspace_monthly.cnt_metric_runs`
  - `bigeye.agg_workspace_monthly.cntd_datasets`
  - `bigeye.agg_workspace_monthly.cntd_billable_metric_runs or cnt_billable_metric_runs`
  - `bigeye.agg_workspace_monthly.cntd_billable_datasets or cnt_billable_datasets`

### mgmt_coverage_trend_monthly
- Display name: Coverage Trend (Monthly)
- Source view: `analytics.bigeye_management_coverage_trend_monthly`
- Formula: Monthly sums and derived coverage percentages
- Grain: `metric_run_month_date`
- Lineage fields:
  - `bigeye.agg_workspace_monthly.metric_run_month`
  - `bigeye.agg_workspace_monthly.cnt_metric_runs`
  - `bigeye.agg_workspace_monthly.cntd_datasets`
  - `bigeye.agg_workspace_monthly.cntd_billable_metric_runs or cnt_billable_metric_runs`
  - `bigeye.agg_workspace_monthly.cntd_billable_datasets or cnt_billable_datasets`

### mgmt_billable_dataset_rank
- Display name: Billable Dataset Rank
- Source view: `analytics.bigeye_management_billable_dataset_rank`
- Formula: `COUNT(*)` runs and `SUM(rows_scanned/rows_matched)` by workspace+dataset for latest month
- Grain: `workspace, dataset, metric_run_month`
- Lineage fields:
  - `bigeye.fact_metric_run.metric_run_at`
  - `bigeye.fact_metric_run.rows_scanned`
  - `bigeye.fact_metric_run.rows_matched`
  - `bigeye.fact_metric_run.metric_id`
  - `bigeye.dim_metric.metric_id`
  - `bigeye.dim_metric.workspace_name`
  - `bigeye.dim_metric.dataset_name`

### mgmt_monitoring_footprint
- Display name: Monitoring Footprint
- Source view: `analytics.bigeye_management_monitoring_footprint`
- Formula: Distinct dataset/metric counts and deploy/mute counts by workspace/source/schema
- Grain: `workspace, source, schema_name`
- Lineage fields:
  - `bigeye.dim_metric.workspace_name`
  - `bigeye.dim_metric.source_name`
  - `bigeye.dim_metric.schema_name`
  - `bigeye.dim_metric.dataset_id`
  - `bigeye.dim_metric.metric_id`
  - `bigeye.dim_metric.metric_is_deployed`
  - `bigeye.dim_metric.is_muted`

### mgmt_health_trend_monthly
- Display name: Management Health Trend (Monthly)
- Source view: `analytics.bigeye_management_health_trend_monthly`
- Formula: Monthly health score rollup (same weighting as workspace health)
- Grain: `metric_run_month_date`
- Lineage fields:
  - `bigeye.agg_workspace_monthly.metric_run_month`
  - `bigeye.agg_workspace_monthly.cnt_metric_runs`
  - `bigeye.agg_workspace_monthly.cntd_datasets`
  - `bigeye.agg_workspace_monthly.cntd_billable_metric_runs or cnt_billable_metric_runs`
  - `bigeye.agg_workspace_monthly.cntd_billable_datasets or cnt_billable_datasets`

## Governance Metrics

### gov_muted_pct
- Display name: Muted Metric %
- Source view: `analytics.bigeye_governance_metric_ownership`
- Formula: `muted_metrics / metrics_owned * 100`
- Grain: `workspace, metric_created_by_id`
- Lineage fields:
  - `bigeye.dim_metric.workspace_name`
  - `bigeye.dim_metric.metric_created_by_id`
  - `bigeye.dim_metric.is_muted`

### gov_deleted_metrics
- Display name: Deleted Metrics Count
- Source view: `analytics.bigeye_governance_metric_ownership`
- Formula: `SUM(CASE metric_deleted_at IS NOT NULL THEN 1 END)`
- Grain: `workspace, metric_created_by_id`
- Lineage fields:
  - `bigeye.dim_metric.metric_deleted_at`
  - `bigeye.dim_metric.metric_created_by_id`
  - `bigeye.dim_metric.workspace_name`

### gov_collection_coverage
- Display name: Collection Coverage
- Source view: `analytics.bigeye_governance_collection_coverage`
- Formula: `COUNT(DISTINCT metric_id)` by collection
- Grain: `workspace_id, collection_name`
- Lineage fields:
  - `bigeye.dim_collection.workspace_id`
  - `bigeye.dim_collection.collection_id`
  - `bigeye.dim_collection.collection_name`
  - `bigeye.fact_collection_metric.collection_id`
  - `bigeye.fact_collection_metric.metric_id`

### gov_rct_column_metric_count
- Display name: RCT Column Metric Count
- Source view: `analytics.bigeye_governance_rct_column_profile`
- Formula: `COUNT(DISTINCT metric_id)` by `rct_column`
- Grain: `rct_column`
- Lineage fields:
  - `bigeye.dim_metric.rct_column`
  - `bigeye.dim_metric.metric_id`

## DataOps Metrics

### dops_hours_since_load
- Display name: Hours Since Load
- Source view: `analytics.bigeye_data_freshness`
- Formula: `EXTRACT(EPOCH FROM (NOW() - latest_loaded_at)) / 3600`
- Grain: `object_name`
- Lineage fields:
  - `bigeye.*._loaded_at_ts` (max by object)

### dops_daily_monitoring_volume_30d
- Display name: Daily Monitoring Volume (30D)
- Source view: `analytics.bigeye_data_daily_volume_30d`
- Formula: Daily `COUNT(*)`, distinct metrics/workspaces, and row sums
- Grain: `run_day`
- Lineage fields:
  - `bigeye.fact_metric_run.metric_run_at`
  - `bigeye.fact_metric_run.metric_id`
  - `bigeye.fact_metric_run.workspace_name`
  - `bigeye.fact_metric_run.workspace_id`
  - `bigeye.fact_metric_run.rows_scanned`
  - `bigeye.fact_metric_run.rows_matched`

### dops_pipeline_run_audit
- Display name: Pipeline Run Audit
- Source table: `analytics.pipeline_runs`
- Formula: direct operational log rows for `pipeline_name LIKE 'bigeye%'`
- Grain: `run_id`
- Lineage fields:
  - `analytics.pipeline_runs.pipeline_name`
  - `analytics.pipeline_runs.status`
  - `analytics.pipeline_runs.started_at`
  - `analytics.pipeline_runs.finished_at`
  - `analytics.pipeline_runs.rows_in_batch`
  - `analytics.pipeline_runs.rows_in_target`

### dops_pipeline_status_trend_30d
- Display name: Pipeline Status Trend (30D)
- Source view: `analytics.bigeye_dataops_pipeline_status_trend_30d`
- Formula: `COUNT(*)` grouped by `run_day, status`
- Grain: `run_day, status`
- Lineage fields:
  - `analytics.pipeline_runs.pipeline_name`
  - `analytics.pipeline_runs.status`
  - `analytics.pipeline_runs.started_at`
  - `analytics.pipeline_runs.rows_in_batch`
  - `analytics.pipeline_runs.rows_in_target`

## Notes
- If Bigeye share schemas evolve, regenerate profile/review artifacts and validate KPI contracts before publishing dashboards.
- Where the share uses variant names (`cntd_billable_metric_runs` vs `cnt_billable_metric_runs`), transformations normalize outputs in analytics views.

## Persona Phase 1 Metrics

### pm_backlog_flow_30d
- Display name: PM Backlog Flow (30D)
- Audience: `project_manager`
- Source view: `analytics.bigeye_pm_backlog_flow_30d`
- Formula: `SUM(net_backlog_delta)`
- Grain: `issue_day`
- Report usage:
  - `tools/bigeye_persona_phase1_report.sql`
  - `superset/bigeye_bootstrap/charts/29_Bigeye_Pack_Persona_Project_Manager_Backlog_Flow_30d.yaml`
- Lineage fields:
  - `bigeye.dim_issue.issue_created_at`
  - `bigeye.dim_issue.issue_closed_at`
  - `bigeye.dim_issue.issue_current_status`

### pm_issue_ack_breach_pct_7d
- Display name: PM Issue Ack Breach % (7D)
- Audience: `project_manager`
- Source view: `analytics.bigeye_pm_issue_ack_breach_7d`
- Formula: `AVG(ack_breach_pct)`
- Grain: `issue_day`
- Report usage:
  - `tools/bigeye_persona_phase1_report.sql`
  - `superset/bigeye_bootstrap/charts/30_Bigeye_Pack_Persona_Project_Manager_Issue_Ack_Breach_7d.yaml`
- Lineage fields:
  - `bigeye.dim_issue.issue_created_at`
  - `bigeye.dim_issue.issue_acked_at`
  - `bigeye.dim_issue.issue_current_status`

### sa_pipeline_success_rate_30d
- Display name: System Admin Pipeline Success Rate (30D)
- Audience: `system_admin`
- Source view: `analytics.bigeye_sa_pipeline_success_rate_30d`
- Formula: `AVG(pipeline_success_rate_pct)`
- Grain: `run_day, pipeline_name`
- Report usage:
  - `tools/bigeye_persona_phase1_report.sql`
  - `superset/bigeye_bootstrap/charts/31_Bigeye_Pack_Persona_System_Admin_Pipeline_Success_Rate_30d.yaml`
- Lineage fields:
  - `analytics.pipeline_runs.pipeline_name`
  - `analytics.pipeline_runs.status`
  - `analytics.pipeline_runs.started_at`

### it_workspace_risk_index
- Display name: IT Workspace Risk Index
- Audience: `it_director`
- Source view: `analytics.bigeye_it_workspace_risk_index`
- Formula: `AVG(workspace_risk_index)`
- Grain: `workspace`
- Report usage:
  - `tools/bigeye_persona_phase1_report.sql`
  - `superset/bigeye_bootstrap/charts/32_Bigeye_Pack_Persona_IT_Director_Workspace_Risk_Index.yaml`
- Lineage fields:
  - `bigeye.fact_metric_run.metric_run_status`
  - `bigeye.fact_metric_run.metric_run_at`
  - `bigeye.dim_metric.workspace_name`
  - `bigeye.dim_metric.is_muted`
  - `bigeye.dim_issue.issue_current_status`
  - `bigeye.dim_issue.is_incident`
  - `bigeye.dim_issue.is_root_cause`
  - `bigeye.dim_issue.num_impacted_objects`

### es_monitor_change_churn_30d
- Display name: Engineering Senior Monitor Change Churn (30D)
- Audience: `engineering_senior`
- Source view: `analytics.bigeye_es_monitor_change_churn_30d`
- Formula: `SUM(revision_events_30d)`
- Grain: `metric_id, workspace, dataset`
- Report usage:
  - `tools/bigeye_persona_phase1_report.sql`
  - `superset/bigeye_bootstrap/charts/33_Bigeye_Pack_Persona_Engineering_Senior_Monitor_Change_Churn_30d.yaml`
- Lineage fields:
  - `bigeye.fact_metric_revision_history.metric_id`
  - `bigeye.fact_metric_revision_history.created_at`
  - `bigeye.fact_metric_revision_history.revision_type`
  - `bigeye.dim_metric.metric_id`
  - `bigeye.dim_metric.workspace_name`
  - `bigeye.dim_metric.dataset_name`

### se_monitor_repeat_failure_count_30d
- Display name: System Engineer Repeat Failure Count (30D)
- Audience: `system_engineer`
- Source view: `analytics.bigeye_se_monitor_repeat_failure_30d`
- Formula: `SUM(failed_runs_30d)`
- Grain: `metric_id, workspace, dataset, metric_run_failure_reason`
- Report usage:
  - `tools/bigeye_persona_phase1_report.sql`
  - `superset/bigeye_bootstrap/charts/34_Bigeye_Pack_Persona_System_Engineer_Monitor_Repeat_Failure_30d.yaml`
- Lineage fields:
  - `bigeye.fact_metric_run.metric_id`
  - `bigeye.fact_metric_run.metric_run_status`
  - `bigeye.fact_metric_run.metric_run_failure_reason`
  - `bigeye.fact_metric_run.metric_run_at`
  - `bigeye.dim_metric.workspace_name`
  - `bigeye.dim_metric.dataset_name`
