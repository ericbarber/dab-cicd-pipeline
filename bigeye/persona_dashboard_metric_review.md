# Bigeye Persona Dashboard Metric Review

## Objective
Define five stakeholder personas and propose the top seven Bigeye metrics each persona should review. This document is for approval before KPI contracts or dashboard builds are changed.

## Scope
- Personas covered: `IT Director`, `Project Manager`, `System Admin`, `Engineering Senior`, `System Engineer`
- Source assets limited to current Bigeye analytics views unless noted otherwise
- Focus is metric quality first, dashboard build second

## Metric Quality Standard
Every metric selected for a persona dashboard should pass these checks:

1. Decision relevance: the metric should support a real action or escalation path.
2. Clear owner: one team should be accountable for responding to the signal.
3. Stable grain: the time grain and grouping should be obvious to the viewer.
4. Traceable lineage: source view and base fields must be documented.
5. Balanced signal: each dashboard should include a mix of health, trend, backlog, and breakdown metrics.
6. Low ambiguity: names should be understandable without Bigeye implementation knowledge.
7. Threshold-ready: the metric should support a target, breach rule, or benchmark.

## Dashboard Composition Standard
Each persona dashboard should aim for:

- `2` summary KPIs
- `2` trend visuals
- `2` breakdown or ranked visuals
- `1` backlog, exceptions, or operational queue visual

This prevents table-heavy dashboards and keeps each role focused on decisions, not raw output volume.

## Availability Status
- `available_now`: backed by current analytics views and existing metric catalog
- `candidate_next`: should be added only after review approval

## Persona Definitions

### IT Director
- Primary decisions: portfolio risk, monitoring maturity, enterprise coverage, operational trust
- Review cadence: weekly summary, monthly trend review
- Success condition: Bigeye is increasing monitoring coverage while reducing unmanaged risk

| Rank | Metric | Metric ID | Source View | Why This Role Needs It | Visual | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Monitoring Health Score | `mgmt_monitoring_health_score` | `analytics.bigeye_management_workspace_health` | Gives one executive score for coverage plus monitoring activity. | KPI + ranked bar by workspace | `available_now` |
| 2 | Billable Dataset Coverage % | `mgmt_billable_dataset_coverage_pct` | `analytics.bigeye_management_workspace_coverage` | Shows whether important datasets are actually monitored. | KPI | `available_now` |
| 3 | Billable Run Coverage % | `mgmt_billable_run_coverage_pct` | `analytics.bigeye_management_workspace_coverage` | Shows whether monitoring is active enough to trust coverage claims. | KPI | `available_now` |
| 4 | Health Trend Monthly | `mgmt_health_trend_monthly` | `analytics.bigeye_management_health_trend_monthly` | Shows whether Bigeye value is improving or regressing over time. | Line trend | `available_now` |
| 5 | Workspace Failure Rate % (30D) | `eng_workspace_failure_rate_pct_30d` | `analytics.bigeye_engineering_workspace_reliability_30d` | Highlights which workspaces create the most data quality risk. | Ranked bar | `available_now` |
| 6 | Hours Since Load | `dops_hours_since_load` | `analytics.bigeye_data_freshness` | Validates whether the reporting layer itself is current. | Exception table or bar | `available_now` |
| 7 | Muted Metric % | `gov_muted_pct` | `analytics.bigeye_governance_metric_ownership` | Detects alert fatigue and governance breakdowns that hide risk. | Ranked bar by owner/workspace | `available_now` |

### Project Manager
- Primary decisions: delivery risk, issue backlog, trend of reliability improvement, team focus
- Review cadence: 2-3 times per week during active delivery
- Success condition: issue backlog is controlled and monitoring trends are improving

| Rank | Metric | Metric ID | Source View | Why This Role Needs It | Visual | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Open Issues | `eng_open_issues` | `analytics.bigeye_engineering_open_issues` | Immediate view of unresolved quality work in flight. | KPI by status | `available_now` |
| 2 | Issue Age Hours | `eng_issue_age_hours` | `analytics.bigeye_engineering_issue_age` | Shows whether quality issues are being resolved quickly enough. | KPI + trend | `available_now` |
| 3 | Issue Backlog Created (30D) | `eng_issue_backlog_created_30d` | `analytics.bigeye_engineering_issue_backlog_trend_30d` | Indicates whether incoming issue demand is rising faster than closure capacity. | Stacked line or bar | `available_now` |
| 4 | Engineering Pass Rate % (30D) | `eng_pass_rate_pct_30d` | `analytics.bigeye_engineering_pass_rate_trend_30d` | Simple signal for whether monitoring outcomes are improving. | Line trend | `available_now` |
| 5 | Failed Runs by Reason (30D) | `eng_failed_runs_by_reason_30d` | `analytics.bigeye_engineering_failure_reason_trend_30d` | Helps explain why the backlog exists and what type of work is needed. | Stacked area or bar | `available_now` |
| 6 | Coverage Trend Monthly | `mgmt_coverage_trend_monthly` | `analytics.bigeye_management_coverage_trend_monthly` | Shows whether the program is expanding useful monitoring coverage. | Dual-axis trend | `available_now` |
| 7 | Monitoring Health Score | `mgmt_monitoring_health_score` | `analytics.bigeye_management_workspace_health` | Provides a concise status for escalation discussions with leadership. | KPI + heatmap | `available_now` |

### System Admin
- Primary decisions: platform reliability, pipeline health, freshness, operational load
- Review cadence: daily
- Success condition: pipelines are current, failures are understood, and operational load is stable

| Rank | Metric | Metric ID | Source View | Why This Role Needs It | Visual | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Hours Since Load | `dops_hours_since_load` | `analytics.bigeye_data_freshness` | First control to confirm the share ingestion is current. | Exception table | `available_now` |
| 2 | Pipeline Runs by Status (30D) | `dops_pipeline_runs_by_status_30d` | `analytics.bigeye_dataops_pipeline_status_trend_30d` | Shows ingestion stability and failure frequency over time. | Stacked line | `available_now` |
| 3 | Metric Runs per Minute (24H) | `eng_metric_runs_per_minute_24h` | `analytics.bigeye_engineering_run_volume_minute_24h` | Detects throughput drops, surges, and scheduler anomalies. | Line trend | `available_now` |
| 4 | Failed Runs by Reason (30D) | `eng_failed_runs_by_reason_30d` | `analytics.bigeye_engineering_failure_reason_trend_30d` | Separates platform faults from data-quality-driven failures. | Ranked stacked bar | `available_now` |
| 5 | Workspace Failure Rate % (30D) | `eng_workspace_failure_rate_pct_30d` | `analytics.bigeye_engineering_workspace_reliability_30d` | Identifies where failures are concentrated operationally. | Ranked bar | `available_now` |
| 6 | Open Issues | `eng_open_issues` | `analytics.bigeye_engineering_open_issues` | Connects platform issues to active remediation work. | KPI by status | `available_now` |
| 7 | Issue Age Hours | `eng_issue_age_hours` | `analytics.bigeye_engineering_issue_age` | Flags unresolved incidents that may need operational escalation. | KPI | `available_now` |

### Engineering Senior
- Primary decisions: reliability posture, technical debt, monitor effectiveness, high-risk datasets
- Review cadence: weekly engineering review
- Success condition: monitoring catches real problems with low noise and actionable ownership

| Rank | Metric | Metric ID | Source View | Why This Role Needs It | Visual | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Engineering Pass Rate % (30D) | `eng_pass_rate_pct_30d` | `analytics.bigeye_engineering_pass_rate_trend_30d` | Core reliability trend for the monitoring estate. | Line trend | `available_now` |
| 2 | Dataset Failure Rate % (30D) | `eng_dataset_failure_rate_pct_30d` | `analytics.bigeye_engineering_dataset_failure` | Finds the datasets creating the most downstream reliability pressure. | Ranked bar | `available_now` |
| 3 | Workspace Failure Rate % (30D) | `eng_workspace_failure_rate_pct_30d` | `analytics.bigeye_engineering_workspace_reliability_30d` | Shows whether failures cluster by team or domain. | Ranked bar | `available_now` |
| 4 | Failed Runs by Reason (30D) | `eng_failed_runs_by_reason_30d` | `analytics.bigeye_engineering_failure_reason_trend_30d` | Distinguishes schema, freshness, null, and other failure patterns. | Stacked trend | `available_now` |
| 5 | Metric Staleness Backlog | `eng_metric_staleness_bucket_count` | `analytics.bigeye_engineering_metric_staleness` | Surfaces monitors that exist but are not providing active coverage. | Donut or bar | `available_now` |
| 6 | Delta Failed Metric Rate % (30D) | `eng_delta_failed_metric_rate_pct_30d` | `analytics.bigeye_engineering_delta_reliability_30d` | Useful where delta runs represent critical orchestration paths. | Ranked bar | `available_now` |
| 7 | Workspace P95 Rows Scanned (30D) | `eng_workspace_p95_rows_scanned_30d` | `analytics.bigeye_engineering_workspace_reliability_30d` | Helps identify expensive monitoring patterns and optimization targets. | Ranked bar | `available_now` |

### System Engineer
- Primary decisions: monitor implementation quality, runtime behavior, schema alignment, event linkage
- Review cadence: daily or per release
- Success condition: monitors are active, aligned to the right columns, and producing useful signals

| Rank | Metric | Metric ID | Source View | Why This Role Needs It | Visual | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Engineering Daily Runs | `eng_daily_runs` | `analytics.bigeye_engineering_daily_status` | Fast view of overall monitor activity and status mix. | Stacked bar | `available_now` |
| 2 | Metric Runs per Minute (24H) | `eng_metric_runs_per_minute_24h` | `analytics.bigeye_engineering_run_volume_minute_24h` | Detects scheduler gaps and noisy runtime bursts. | Line trend | `available_now` |
| 3 | Failed Runs by Reason (30D) | `eng_failed_runs_by_reason_30d` | `analytics.bigeye_engineering_failure_reason_trend_30d` | Supports fast triage of implementation and runtime defects. | Stacked trend | `available_now` |
| 4 | Dataset Failure Rate % (30D) | `eng_dataset_failure_rate_pct_30d` | `analytics.bigeye_engineering_dataset_failure` | Shows where monitor definitions are producing repeated failures. | Ranked bar | `available_now` |
| 5 | Metric Staleness Backlog | `eng_metric_staleness_bucket_count` | `analytics.bigeye_engineering_metric_staleness` | Reveals monitors that are not running or not producing fresh evidence. | Donut or bar | `available_now` |
| 6 | RCT Column Metric Count | `gov_rct_column_metric_count` | `analytics.bigeye_governance_rct_column_profile` | Validates which source columns actually carry monitor coverage. | Ranked bar | `available_now` |
| 7 | Hours Since Load | `dops_hours_since_load` | `analytics.bigeye_data_freshness` | Prevents debugging stale output as if it were a current runtime issue. | Exception table | `available_now` |

## Cross-Persona Priority Metrics
These metrics appear across multiple personas and should be treated as phase-1 shared assets:

| Metric ID | Personas | Reason |
| --- | --- | --- |
| `eng_failed_runs_by_reason_30d` | `Project Manager`, `System Admin`, `Engineering Senior`, `System Engineer` | Most reusable explanation layer for failures. |
| `dops_hours_since_load` | `IT Director`, `System Admin`, `System Engineer` | Trust gate for the entire reporting pack. |
| `mgmt_monitoring_health_score` | `IT Director`, `Project Manager` | Best summary KPI for leadership-level status. |
| `eng_pass_rate_pct_30d` | `Project Manager`, `Engineering Senior` | Common trend metric for overall reliability. |
| `eng_issue_age_hours` | `Project Manager`, `System Admin` | Strong signal for unresolved operational debt. |
| `eng_metric_staleness_bucket_count` | `Engineering Senior`, `System Engineer` | Important for monitor usefulness and coverage quality. |

## Review Questions
Use these questions during approval:

1. Does each persona dashboard answer a real weekly or daily decision?
2. Are any of the selected metrics vanity metrics with no action owner?
3. Do any personas need a different split between executive KPIs and drill-down metrics?
4. Should any `available_now` metric be deferred because it is not trustworthy enough yet?
5. Are there missing metrics that require a new KPI contract before dashboard build begins?

## Proposed Approval Outcome
After review, approve one of these states:

- `approve_as_is`: use these seven metrics per persona for dashboard build
- `approve_with_edits`: keep persona structure but swap selected metrics
- `hold_for_kpi_contract`: define new KPIs before dashboards are built

## Recommended Next Step
If this document is approved, the next implementation artifacts should be:

1. Persona-to-chart mapping in Superset
2. Updates to `bigeye/kpi_dictionary.yaml` for any newly approved KPI contracts
3. Dashboard YAML assets grouped by persona
