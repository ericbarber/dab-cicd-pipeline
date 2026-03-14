# Bigeye Persona Dashboard Calculation Guide

## Purpose
This guide explains how the persona dashboard charts are calculated so users can interpret the reports with confidence. Each chart includes:

- the source view
- the calculation logic
- the reporting grain
- how to interpret the result
- what to watch for when reviewing the signal

## Interpretation Rules
- Percent metrics are intended to be read on a `0-100` scale unless stated otherwise.
- Count metrics should be interpreted with their grain in mind. Daily counts, monthly counts, and grouped counts answer different questions.
- A strong chart is one that supports a decision, not one that is merely large or active.
- When a chart uses rollups, the underlying view is the source of truth for the normalized calculation.

## Executive and Management Charts

### Mgmt: Monitoring Footprint
- Source view: `analytics.bigeye_management_monitoring_footprint`
- Calculation:
  - `datasets_monitored = COUNT(DISTINCT dataset_id)`
  - `metrics_monitored = COUNT(DISTINCT metric_id)`
  - `metrics_deployed = COUNT(*) WHERE metric_is_deployed = true`
  - `metrics_muted = COUNT(*) WHERE is_muted = true`
- Grain: `workspace, source, schema_name`
- Interpretation:
  - Use this chart to understand where Bigeye controls exist and how broadly they are deployed.
  - High footprint with high muting can indicate monitoring waste or poor alert design.

### Mgmt: Health Trend (Monthly)
- Source view: `analytics.bigeye_management_health_trend_monthly`
- Calculation:
  - `monitoring_health_score = (billable_dataset_coverage_pct * 0.45) + (billable_run_coverage_pct * 0.45) + (scaled_run_volume * 0.10)`
- Grain: `metric_run_month_date`
- Interpretation:
  - This is the management trend of monitoring program health.
  - An upward trend indicates more effective and more active monitoring coverage.

### Mgmt: Run Volume Trend (Monthly)
- Source view: `analytics.bigeye_management_health_trend_monthly`
- Calculation:
  - `cnt_metric_runs = SUM(cnt_metric_runs)`
- Grain: `metric_run_month_date`
- Interpretation:
  - Use this chart separately from the health score to understand the volume of monthly monitoring activity.
  - High volume without stable health can indicate scale without process quality.

### Mgmt: Workspace Coverage (Latest Month)
- Source view: `analytics.bigeye_management_workspace_coverage`
- Calculation:
  - `billable_dataset_coverage_pct = cntd_billable_datasets / NULLIF(cntd_datasets, 0) * 100`
- Grain: `workspace_name, metric_run_month`
- Interpretation:
  - Shows how much of the monitored dataset footprint is billable or in-scope for management reporting.

### Mgmt: Billable Run Coverage (Latest Month)
- Source view: `analytics.bigeye_management_workspace_coverage`
- Calculation:
  - `billable_run_coverage_pct = cntd_billable_metric_runs / NULLIF(cnt_metric_runs, 0) * 100`
- Grain: `workspace_name, metric_run_month`
- Interpretation:
  - Measures active run coverage, not just monitor existence.
  - Higher values indicate that monitoring is producing recurring operational evidence.

### Mgmt: Coverage Trend Visual
- Source view: `analytics.bigeye_management_coverage_trend_monthly`
- Calculation:
  - `billable_run_coverage_pct = SUM(cntd_billable_metric_runs) / NULLIF(SUM(cnt_metric_runs), 0) * 100`
  - `billable_dataset_coverage_pct = SUM(cntd_billable_datasets) / NULLIF(SUM(cntd_datasets), 0) * 100`
- Grain: `metric_run_month_date`
- Interpretation:
  - Use this to see whether monitoring coverage is improving over time.
  - Improvement in both lines indicates healthier monitoring adoption.

## Project Manager Charts

### PM: Backlog Flow (30D)
- Source view: `analytics.bigeye_pm_backlog_flow_30d`
- Calculation:
  - `issues_created = COUNT(issue_id) by create day`
  - `issues_closed = COUNT(issue_id) by close day`
  - `net_backlog_delta = issues_created - issues_closed`
- Grain: `issue_day`
- Interpretation:
  - Positive backlog delta means the team is accumulating work faster than it is closing it.
  - Negative or neutral delta indicates healthier delivery flow.

### PM: Issue Ack Breach (7D)
- Source view: `analytics.bigeye_pm_issue_ack_breach_7d`
- Calculation:
  - `ack_breach_pct = issues_not_acked_within_sla / NULLIF(new_issues, 0) * 100`
  - SLA is based on acknowledgement within 24 hours
- Grain: `issue_day`
- Interpretation:
  - High breach rates indicate weak response discipline and increased delivery risk.

### Eng: Open Issues by Status
- Source view: `analytics.bigeye_engineering_open_issues`
- Calculation:
  - `issues = COUNT(*) WHERE issue_current_status <> 'closed'`
- Grain: `issue_status`
- Interpretation:
  - This is the active backlog split by status.
  - It helps distinguish work waiting for action from work already in progress.

### Eng: Open Issue Aging
- Source view: `analytics.bigeye_engineering_issue_age`
- Calculation:
  - `avg_age_hours = AVG(NOW() - issue_created_at)`
  - `max_age_hours = MAX(NOW() - issue_created_at)`
- Grain: `issue_status`
- Interpretation:
  - Higher age indicates unresolved quality debt.
  - Large gaps between average and max age suggest a few severe aging outliers.

## System Admin Charts

### SA: Pipeline Success Rate (30D)
- Source view: `analytics.bigeye_sa_pipeline_success_rate_30d`
- Calculation:
  - `pipeline_success_rate_pct = successful_runs / NULLIF(total_runs, 0) * 100`
- Grain: `run_day, pipeline_name`
- Interpretation:
  - This is the primary control measure for Bigeye pipeline stability.

### DataOps: Pipeline Status Trend (30D)
- Source view: `analytics.bigeye_dataops_pipeline_status_trend_30d`
- Calculation:
  - `runs = COUNT(*) grouped by run_day and status`
- Grain: `run_day, status`
- Interpretation:
  - Use this to understand the composition of pipeline outcomes, not just the success percentage.

### DataOps: Freshness by Object
- Source view: `analytics.bigeye_data_freshness`
- Calculation:
  - `latest_loaded_at = MAX(_loaded_at_ts) by object`
  - freshness is interpreted from the timestamp recency
- Grain: `object_name`
- Interpretation:
  - If the latest load timestamp is stale, downstream charts may be technically correct but operationally outdated.

### Eng: Metric Runs per Minute (24H)
- Source view: `analytics.bigeye_engineering_run_volume_minute_24h`
- Calculation:
  - `metric_runs = COUNT(*) grouped by minute`
- Grain: `run_minute`
- Interpretation:
  - Sudden gaps suggest scheduler or ingestion disruption.
  - Large spikes can indicate bursts, retries, or unstable scheduling behavior.

## Engineering Charts

### Eng: Pass Rate Trend (30D)
- Source view: `analytics.bigeye_engineering_pass_rate_trend_30d`
- Calculation:
  - `pass_rate_pct = passed_runs / NULLIF(total_runs, 0) * 100`
- Grain: `run_day`
- Interpretation:
  - This is the broad reliability signal for the monitoring estate.
  - Trend is more important than isolated daily movement.

### Eng: Failure Reason Trend (30D)
- Source view: `analytics.bigeye_engineering_failure_reason_trend_30d`
- Calculation:
  - `failed_runs = COUNT(*) WHERE metric_run_status IN ('failed', 'error')`
  - Failure reasons are normalized into top reasons plus an `other` bucket
- Grain: `metric_run_failure_reason`
- Interpretation:
  - Use this to identify the dominant types of quality or monitor failure entering the system.

### Eng: Workspace Failure Rate (30D)
- Source view: `analytics.bigeye_engineering_workspace_reliability_30d`
- Calculation:
  - `failure_rate_pct = failed_runs / NULLIF(total_runs, 0) * 100`
- Grain: `workspace`
- Interpretation:
  - This identifies which workspace carries the highest defect concentration.

### Eng: Dataset Failure Rate (Top)
- Source view: `analytics.bigeye_engineering_dataset_failure`
- Calculation:
  - `failure_rate_pct = failed_runs / NULLIF(total_runs, 0) * 100`
  - View applies a run threshold to reduce low-volume noise
- Grain: `workspace, dataset`
- Interpretation:
  - Use this to prioritize the datasets creating the most repeated monitoring pain.

### Eng: Metric Staleness Backlog
- Source view: `analytics.bigeye_engineering_metric_staleness`
- Calculation:
  - `COUNT(*) by staleness_bucket`
  - Buckets are derived from the time since the metric last ran
- Grain: `staleness_bucket`
- Interpretation:
  - High stale counts indicate monitors that exist but are not contributing active control value.

### Eng: Workspace P95 Rows Scanned (30D)
- Source view: `analytics.bigeye_engineering_workspace_reliability_30d`
- Calculation:
  - `p95_rows_scanned = percentile_cont(0.95) within group (order by rows_scanned)`
- Grain: `workspace`
- Interpretation:
  - Use this to identify high-cost monitoring patterns and tuning opportunities.

### ES: Monitor Change Churn (30D)
- Source view: `analytics.bigeye_es_monitor_change_churn_30d`
- Calculation:
  - `revision_events_30d = COUNT(DISTINCT revision event) by metric`
  - `revision_type_count = COUNT(DISTINCT revision type)`
- Grain: `workspace, dataset, metric_name`
- Interpretation:
  - High churn suggests unstable configuration, repeated tuning, or unclear design standards.

### SE: Monitor Repeat Failure (30D)
- Source view: `analytics.bigeye_se_monitor_repeat_failure_30d`
- Calculation:
  - `failed_runs_30d = COUNT(*) WHERE metric_run_status IN ('failed', 'error')`
  - `failed_days_30d = COUNT(DISTINCT run day with failure)`
- Grain: `workspace, dataset, metric_name, metric_run_failure_reason`
- Interpretation:
  - This isolates monitors that repeatedly fail and are candidates for redesign or threshold adjustment.

### Eng: Daily Run Status
- Source view: `analytics.bigeye_engineering_daily_status`
- Calculation:
  - `runs = COUNT(*) grouped by run_day and run_status`
- Grain: `run_day, run_status`
- Interpretation:
  - Useful for seeing the operational mix of pass, fail, and other statuses over time.

## Governance Charts

### Gov: Ownership and Mute Posture
- Source view: `analytics.bigeye_governance_metric_ownership`
- Calculation:
  - `metrics_owned = COUNT(*) by owner and workspace`
  - `muted_metrics = COUNT(*) WHERE is_muted = true`
  - `muted_pct = muted_metrics / NULLIF(metrics_owned, 0) * 100`
- Grain: `workspace, metric_created_by_id`
- Interpretation:
  - High muting can indicate alert fatigue, weak process control, or ineffective monitor design.

### Gov: RCT Column Utilization Profile
- Source view: `analytics.bigeye_governance_rct_column_profile`
- Calculation:
  - `metric_count = COUNT(DISTINCT metric_id) by rct_column`
- Grain: `rct_column`
- Interpretation:
  - This shows where monitoring is concentrated by source column and helps validate control coverage across critical fields.

## Confidence Notes
- The persona dashboards are built from normalized `analytics.*` views, not raw Snowflake share tables, so field name variation is already handled in the reporting layer.
- Where issue lifecycle fields are optional in the share, the views are designed to fall back safely instead of silently breaking the whole reporting model.
- If a chart value appears surprising, validate the source view first. The source view named in this guide is the correct place to inspect the calculation logic.
