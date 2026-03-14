\pset pager off
\x off

-- Core ingested objects
COMMENT ON TABLE bigeye.dim_metric IS 'Metric dimension from Bigeye share. Defines monitor metadata, ownership, dataset/column context, and deployment/mute status.';
COMMENT ON TABLE bigeye.fact_metric_run IS 'Metric run fact from Bigeye share. One row per monitor execution with status, timing, and scan/match volumes.';
COMMENT ON TABLE bigeye.dim_issue IS 'Issue dimension from Bigeye share. Tracks monitor issues, status lifecycle, and priority/activity attributes.';
COMMENT ON TABLE bigeye.dim_collection IS 'Collection dimension from Bigeye share. Describes monitor collections and ownership.';
COMMENT ON TABLE bigeye.fact_collection_metric IS 'Bridge between collections and metrics.';
COMMENT ON TABLE bigeye.dim_delta IS 'Delta check dimension with source/target dataset context and latest run stats.';
COMMENT ON TABLE bigeye.fact_delta_run IS 'Delta check run fact with failure counts and run timing.';
COMMENT ON TABLE bigeye.agg_workspace_monthly IS 'Monthly workspace aggregate used for management coverage and billing-oriented KPIs.';
COMMENT ON TABLE bigeye.dim_linked_columns IS 'Optional Bigeye object: linked column metadata where available.';
COMMENT ON TABLE bigeye.dim_template IS 'Optional Bigeye object: monitor template metadata.';
COMMENT ON TABLE bigeye.fact_column_profile IS 'Optional Bigeye object: column-level profiling results.';
COMMENT ON TABLE bigeye.fact_metric_revision_history IS 'Optional Bigeye object: metric configuration change history.';
COMMENT ON TABLE bigeye.fact_table_profile IS 'Optional Bigeye object: table-level profiling snapshots.';
COMMENT ON TABLE bigeye.fact_workspace_access IS 'Optional Bigeye object: workspace access activity footprint.';

-- Engineering views
COMMENT ON VIEW analytics.bigeye_engineering_daily_status IS 'Daily engineering run-status control chart showing how monitor execution outcomes shift across the last 14 days.';
COMMENT ON VIEW analytics.bigeye_engineering_pass_rate_trend_30d IS 'Daily reliability trend showing total runs, failed runs, passed runs, and pass-rate percentage across the last 30 days.';
COMMENT ON VIEW analytics.bigeye_engineering_failure_reason_trend_30d IS 'Failure-mode trend showing daily failed-run counts by normalized failure reason across the last 30 days.';
COMMENT ON VIEW analytics.bigeye_engineering_run_volume_minute_24h IS 'Minute-level workload view showing Bigeye run volume over the last 24 hours.';
COMMENT ON VIEW analytics.bigeye_engineering_dataset_failure IS 'Dataset-level reliability profile highlighting where monitor failures concentrate over the last 30 days.';
COMMENT ON VIEW analytics.bigeye_engineering_open_issues IS 'Engineering backlog view of open issue counts and average priority by current status.';
COMMENT ON VIEW analytics.bigeye_engineering_workspace_reliability_30d IS 'Workspace reliability summary combining pass rate, failure rate, and p95 rows scanned over the last 30 days.';
COMMENT ON VIEW analytics.bigeye_engineering_metric_staleness IS 'Metric freshness backlog that categorizes monitors as active, stale, or never run based on last execution timestamp.';
COMMENT ON VIEW analytics.bigeye_engineering_issue_age IS 'Engineering aging profile showing average and maximum age in hours for open issues by status.';
COMMENT ON VIEW analytics.bigeye_engineering_issue_backlog_trend_30d IS 'Daily backlog-arrival trend showing how many new issues enter the system and which status stream they flow into over the last 30 days.';
COMMENT ON VIEW analytics.bigeye_engineering_delta_reliability_30d IS 'Delta-check reliability summary showing runs, evaluated metrics, failed metrics, and failed-metric rate over the last 30 days.';
COMMENT ON VIEW analytics.bigeye_pm_backlog_flow_30d IS 'Project-manager backlog flow over the last 30 days: issues created, closed, and net backlog delta by day.';
COMMENT ON VIEW analytics.bigeye_pm_issue_ack_breach_7d IS 'Project-manager acknowledgement SLA posture over the last 7 days using a 24-hour acknowledgement target.';
COMMENT ON VIEW analytics.bigeye_sa_pipeline_success_rate_30d IS 'System-admin pipeline success rate by day and pipeline for Bigeye-related pipelines over the last 30 days.';
COMMENT ON VIEW analytics.bigeye_it_workspace_risk_index IS 'IT-director workspace risk index combining failure rate, stale monitor posture, muted metrics, and open incident burden.';
COMMENT ON VIEW analytics.bigeye_es_monitor_change_churn_30d IS 'Engineering-senior monitor change churn showing metrics with the most configuration revisions over the last 30 days.';
COMMENT ON VIEW analytics.bigeye_se_monitor_repeat_failure_30d IS 'System-engineer repeat failure profile showing monitors that repeatedly fail over the last 30 days.';

-- Management views
COMMENT ON VIEW analytics.bigeye_management_workspace_coverage IS 'Latest-month management coverage view showing monitored, billable, and controlled Bigeye footprint.';
COMMENT ON VIEW analytics.bigeye_management_coverage_trend IS 'Monthly aggregate coverage trend using native metric_run_month representation.';
COMMENT ON VIEW analytics.bigeye_management_coverage_trend_monthly IS 'Monthly coverage trend normalized to a date axis, showing billable run and dataset coverage over time.';
COMMENT ON VIEW analytics.bigeye_management_billable_dataset_rank IS 'Latest-month ranking of billable datasets by run volume and workload intensity.';
COMMENT ON VIEW analytics.bigeye_management_workspace_health IS 'Latest-month workspace monitoring health view with the composite score and its coverage components.';
COMMENT ON VIEW analytics.bigeye_management_health_trend_monthly IS 'Monthly operational excellence trend centered on the composite monitoring health score.';
COMMENT ON VIEW analytics.bigeye_management_monitoring_footprint IS 'Monitoring footprint by workspace, source, and schema showing where Bigeye controls are deployed or muted.';

-- Governance views
COMMENT ON VIEW analytics.bigeye_governance_metric_ownership IS 'Governance ownership posture showing accountability, muted metrics, and deleted-monitor exposure by owner and workspace.';
COMMENT ON VIEW analytics.bigeye_governance_collection_coverage IS 'Governance grouping view showing the number of metrics mapped to each collection.';
COMMENT ON VIEW analytics.bigeye_governance_rct_column_profile IS 'RCT_COLUMN coverage profile showing the source-column values used in DIM_METRIC and the number of metrics defined for each value.';

-- DataOps views
COMMENT ON VIEW analytics.bigeye_data_freshness IS 'Data freshness control view showing the latest load timestamp by Bigeye object in the reporting layer.';
COMMENT ON VIEW analytics.bigeye_data_daily_volume_30d IS 'Daily Bigeye workload view showing run volume and scan or match intensity over the last 30 days.';
COMMENT ON VIEW analytics.bigeye_dataops_pipeline_status_trend_30d IS 'Daily DataOps control chart showing Bigeye pipeline run counts by status over the last 30 days.';

-- Key metric columns
COMMENT ON COLUMN analytics.bigeye_engineering_pass_rate_trend_30d.pass_rate_pct IS 'Percentage of passed runs out of total runs for each day, calculated as passed_runs / total_runs.';
COMMENT ON COLUMN analytics.bigeye_management_workspace_health.monitoring_health_score IS 'Composite score equal to billable dataset coverage (45%), billable run coverage (45%), and scaled volume factor (10%).';
COMMENT ON COLUMN analytics.bigeye_governance_rct_column_profile.rct_column IS 'Value from DIM_METRIC.RCT_COLUMN, typically the source database column name tied to the metric.';
COMMENT ON COLUMN analytics.bigeye_governance_rct_column_profile.metric_count IS 'Count of distinct metrics defined for the given RCT_COLUMN value.';
COMMENT ON COLUMN analytics.bigeye_pm_backlog_flow_30d.net_backlog_delta IS 'Issues created minus issues closed for the day.';
COMMENT ON COLUMN analytics.bigeye_pm_backlog_flow_30d.net_backlog_delta_rolling_30d IS 'Running cumulative net backlog delta across the current 30-day review window.';
COMMENT ON COLUMN analytics.bigeye_pm_issue_ack_breach_7d.ack_breach_pct IS 'Percent of new issues not acknowledged within 24 hours.';
COMMENT ON COLUMN analytics.bigeye_sa_pipeline_success_rate_30d.pipeline_success_rate_pct IS 'Percent of pipeline runs in successful/completed states.';
COMMENT ON COLUMN analytics.bigeye_it_workspace_risk_index.workspace_risk_index IS 'Composite risk score capped at 100 using failure, stale-monitor, muted, and incident components.';
COMMENT ON COLUMN analytics.bigeye_es_monitor_change_churn_30d.revision_events_30d IS 'Number of distinct revision events recorded for the metric over the last 30 days.';
COMMENT ON COLUMN analytics.bigeye_se_monitor_repeat_failure_30d.failed_runs_30d IS 'Number of failed/error runs for the metric and reason over the last 30 days.';
