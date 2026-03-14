# Bigeye Reporting User Guide

## Purpose
This guide explains how to interpret the Bigeye dashboards and report outputs in this repository, including metric definitions, intended decisions, and common caveats.

## Source Of Truth
Use these files as the authoritative inputs for future Bigeye report design and regeneration:
- stakeholder request index: `bigeye/soul/index.yaml`
- persona request contracts: `bigeye/soul/*.yaml`
- report generation rules: `bigeye/soul/report_generation_rules.yaml`
- metric catalog and lineage: `bigeye/report_metric_catalog.yaml`

## Audience and Dashboards
- `Bigeye Pack 01 | Shared | Management Coverage and Health`
- `Bigeye Pack 02 | Shared | Engineering Quality and Reliability`
- `Bigeye Pack 03 | Shared | Governance and Control Coverage`
- `Bigeye Pack 04 | Shared | DataOps Freshness and Pipeline Stability`
- `Bigeye Pack 05 | Persona | IT Director`
- `Bigeye Pack 06 | Persona | Project Manager`
- `Bigeye Pack 07 | Persona | System Admin`
- `Bigeye Pack 08 | Persona | Engineering Senior`
- `Bigeye Pack 09 | Persona | System Engineer`

## How To Read The Reports
1. Start with trend panels (line charts) to identify direction and anomalies.
2. Use ranked tables for root-cause and ownership drill-down.
3. Cross-check freshness and pipeline status before acting on anomalies.
4. Use governance views to assign ownership and reduce muted-monitor risk.

## Metric Dictionary

### Engineering Metrics
- `pass_rate_pct` (`analytics.bigeye_engineering_pass_rate_trend_30d`)
  - Definition: `passed_runs / total_runs * 100` per day.
  - Interpretation: Higher is better. Sustained drops indicate reliability regression.
  - Typical action: Investigate top failure reasons and affected datasets.

- `failed_runs` by reason (`analytics.bigeye_engineering_failure_reason_trend_30d`)
  - Definition: Daily failed run count by normalized failure reason (top reasons + `other`).
  - Interpretation: Concentration in one reason often indicates systemic issue.
  - Typical action: Prioritize remediation by highest and fastest-growing reasons.

- `metric_runs` per minute (`analytics.bigeye_engineering_run_volume_minute_24h`)
  - Definition: Count of metric runs per minute over last 24h.
  - Interpretation: Detects scheduling bursts, gaps, and throughput bottlenecks.
  - Typical action: Tune scheduling windows and warehouse utilization.

- `failure_rate_pct` (`analytics.bigeye_engineering_workspace_reliability_30d`)
  - Definition: `failed_runs / total_runs * 100` by workspace.
  - Interpretation: Compare workspace quality posture.
  - Typical action: Focus on outlier workspaces with high failure rates.

- `staleness_bucket` (`analytics.bigeye_engineering_metric_staleness`)
  - Definition: Freshness classification from last run timestamp.
  - Interpretation: `stale_30d_plus` and `never_run` imply monitoring blind spots.
  - Typical action: Re-enable stale monitors or retire invalid monitors.

### Management Metrics
- `billable_run_coverage_pct` (`analytics.bigeye_management_coverage_trend_monthly`)
  - Definition: Billable metric runs divided by total metric runs.
  - Interpretation: Higher suggests better monetized monitoring coverage.
  - Typical action: Expand billable coverage for strategic workspaces.

- `billable_dataset_coverage_pct` (`analytics.bigeye_management_coverage_trend_monthly`)
  - Definition: Billable datasets divided by monitored datasets.
  - Interpretation: Higher indicates stronger coverage of critical datasets.
  - Typical action: Prioritize high-value datasets with low billable coverage.

- `monitoring_health_score` (`analytics.bigeye_management_workspace_health`, `analytics.bigeye_management_health_trend_monthly`)
  - Definition: Weighted composite (dataset coverage 45%, run coverage 45%, scaled run volume 10%).
  - Interpretation: Single normalized score for executive tracking.
  - Typical action: Use for quarterly targets and workspace-level scorecards.

### Governance Metrics
- `muted_pct` (`analytics.bigeye_governance_metric_ownership`)
  - Definition: Muted metrics divided by total owned metrics.
  - Interpretation: High values may indicate alert fatigue or governance drift.
  - Typical action: Review mute rationale and enforce ownership standards.

- `metric_count` by `rct_column` (`analytics.bigeye_governance_rct_column_profile`)
  - Definition: Count of distinct metrics defined for each `DIM_METRIC.RCT_COLUMN` value.
  - Interpretation: Shows which source columns are carrying monitoring coverage and where coverage is concentrated.
  - Typical action: Confirm important operational columns are monitored and identify sparse or placeholder column mappings.

### Data Ops Metrics
- `hours_since_load` (`analytics.bigeye_data_freshness`)
  - Definition: Hours elapsed since latest load timestamp per object.
  - Interpretation: Large values indicate ingest delay or source latency.
  - Typical action: Check source availability, connector, and pipeline scheduling.

- `metric_runs`, `rows_scanned`, `rows_matched` (`analytics.bigeye_data_daily_volume_30d`)
  - Definition: Daily workload and processing volume indicators.
  - Interpretation: Use for capacity planning and anomaly triage.
  - Typical action: Rebalance compute and schedule heavy windows.

- `runs` by pipeline status (`analytics.bigeye_dataops_pipeline_status_trend_30d`)
  - Definition: Daily count of pipeline executions by status.
  - Interpretation: Failure spikes indicate orchestration or dependency instability.
  - Typical action: Correlate with deployment changes and upstream incidents.

## Common Caveats
- Secure-view constraints can hide or transform fields by role; some columns may be intentionally excluded during ingest.
- Monthly fields can arrive in timestamp or text variants; this repo normalizes month trend views for consistent charting.
- Failure reasons are bucketed to top categories plus `other` to keep visuals readable and performant.

## Recommended Operating Rhythm
- Daily: Engineering and Data Ops trend checks.
- Weekly: Governance ownership/mute review and backlog aging review.
- Monthly: Management coverage + health score review and improvement plan.

## Where Descriptions Live
- Database metadata comments: run `just bigeye-describe`
- SQL report packs: files in `tools/bigeye_*_report.sql`
- Dashboard and dataset descriptions: files in `superset/bigeye_bootstrap/`
