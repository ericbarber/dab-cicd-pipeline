# Bigeye Persona Metric Deep Review

## Purpose
This document replaces the earlier lightweight persona dashboard mapping with a deeper review of what each stakeholder actually needs from Bigeye reporting.

The goal is not to reuse whatever metrics already exist. The goal is to define:

1. The decisions each persona needs to make.
2. The analytic questions required to support those decisions.
3. The right metrics for those questions.
4. Which metrics are already supported.
5. Which metrics require new KPI contracts, new views, or better source modeling.

## Review Standard
Every persona metric should satisfy all of the following:

1. Decision-linked: the role can act on the metric.
2. Role-specific: the metric is materially more useful to that persona than to a generic audience.
3. Interpretable: the meaning is clear without deep Bigeye implementation knowledge.
4. Governable: an owner and response path exist.
5. Stable: the metric has a defined grain, denominator, and refresh expectation.
6. Comparable: the metric supports trend, benchmark, rank, or threshold.
7. Traceable: the base fields and transformations are known.

## Design Problem In The Current Dashboards
The current persona dashboards are useful as a first bootstrap, but they have three structural weaknesses:

1. They over-reuse reliability and coverage metrics across roles.
2. They lean too heavily on currently materialized views instead of persona needs.
3. They underuse important source assets in the share:
   - `bigeye.fact_metric_revision_history`
   - `bigeye.fact_column_profile`
   - `bigeye.fact_table_profile`
   - `bigeye.dim_template`
   - `bigeye.dim_linked_columns`
   - `bigeye.dim_issue` detailed lifecycle fields

## Source Potential Review
The Snowflake share provides more analytic potential than the current dashboards expose.

### Strong Existing Sources
- `bigeye.dim_metric`
  - Ownership, deployment, schedule, threshold, category, dataset, source, schema, `rct_column`
- `bigeye.fact_metric_run`
  - Runtime status, failure reason, timing, row volume, issue linkage
- `bigeye.dim_issue`
  - Issue age, acknowledgement, closure, incident/root-cause, impacted objects, activity
- `bigeye.agg_workspace_monthly`
  - Monitoring coverage and billable coverage

### Underused High-Value Sources
- `bigeye.fact_metric_revision_history`
  - Monitor change velocity, churn, deleted metrics, change concentration, governance volatility
- `bigeye.fact_column_profile`
  - Field types, profile coverage, nullability, regex match quality, outlier counts
- `bigeye.fact_table_profile`
  - Table profiling coverage, sample/full row counts, status
- `bigeye.dim_template`
  - Template standardization, custom-vs-template monitor design
- `bigeye.dim_linked_columns`
  - Explicit linkage from metric to modeled columns, where available

## Persona Review Method
Each persona section below includes:

- What this role is trying to decide
- What bad outcome they are trying to prevent
- What questions they need answered
- Proposed top metrics
- Current support status
- Why each metric belongs to that persona
- Gaps requiring new analytics work

## Persona 1: IT Director

### What This Role Decides
- Whether the Bigeye program is reducing enterprise monitoring risk
- Whether monitoring coverage is expanding in strategic areas
- Whether governance posture supports trust in alerts and reporting
- Whether leadership should invest more, hold steady, or intervene

### Bad Outcomes To Prevent
- Large monitoring footprint with low trust
- High muted-monitor posture hiding risk
- Growth in monitor count without growth in meaningful coverage
- Reporting decisions made on stale or under-adopted assets

### Questions This Role Needs Answered
1. Are we increasing trusted monitoring coverage on important datasets?
2. Is the monitoring program healthy enough to rely on operationally?
3. Where is enterprise risk concentrated by workspace or domain?
4. Are we overbuilding monitors without clear ownership or adoption?
5. Is leadership seeing progress, stagnation, or decay over time?

### Recommended Top Metrics
| Rank | Metric | Why It Matters | Current Support |
| --- | --- | --- | --- |
| 1 | Trusted Coverage Score | Combines deployment, run activity, and mute posture into one executive readiness score. | `new_kpi_required` |
| 2 | Billable Dataset Coverage % | Measures coverage of strategically important datasets. | `available_now` |
| 3 | Active Monitor Coverage % | Distinguishes configured monitors from monitors that actually run. | `new_view_required` |
| 4 | Monitoring Health Trend | Executive trend of coverage plus reliability. | `available_now_partial` |
| 5 | Workspace Risk Index | Ranks workspaces using failures, stale monitors, muted posture, and issue burden. | `new_view_required` |
| 6 | Governance Drift Rate | Measures growth in muted, deleted, or unowned metrics over time. | `new_view_required` |
| 7 | Reporting Freshness Trust | Confirms whether leadership is looking at current data. | `available_now` |

### Keep / Replace Assessment
- Keep:
  - `mgmt_billable_dataset_coverage_pct`
  - `mgmt_health_trend_monthly`
  - `dops_hours_since_load`
- Replace or elevate:
  - `mgmt_monitoring_health_score` should become an executive trust metric, not just reuse the workspace score table.
  - `gov_muted_pct` is useful, but too narrow on its own for leadership.
- Missing:
  - a real workspace risk rollup
  - a trusted coverage KPI
  - governance drift over time

### New Metrics Needed
- `it_trusted_coverage_score`
  - Candidate formula: weighted score using active monitors, deployed monitors, billable dataset coverage, and inverse muted rate
  - Candidate sources: `dim_metric`, `fact_metric_run`, `agg_workspace_monthly`
- `it_workspace_risk_index`
  - Candidate formula: weighted composite of failure rate, open incidents, stale metrics, muted posture
  - Candidate sources: `fact_metric_run`, `dim_issue`, `dim_metric`
- `it_governance_drift_rate_30d`
  - Candidate formula: net new muted/deleted/unowned metrics over trailing 30 days
  - Candidate sources: `fact_metric_revision_history`, `dim_metric`

## Persona 2: Project Manager

### What This Role Decides
- Whether delivery scope is threatened by data quality risk
- Which quality issues are aging and need coordination
- Whether teams are reducing failure pressure sprint over sprint
- Whether ownership is clear enough to move work

### Bad Outcomes To Prevent
- Growing issue backlog with no clear owners
- Incidents remaining open with low activity
- Delivery plans slipping because quality work is invisible
- Teams optimizing failure counts while ignoring backlog age or impact

### Questions This Role Needs Answered
1. How much unresolved quality work exists right now?
2. Is the backlog getting older or younger?
3. Which teams or workstreams are accumulating the most risk?
4. Are incidents acknowledged and closed fast enough?
5. What failure types are creating the most planning disruption?

### Recommended Top Metrics
| Rank | Metric | Why It Matters | Current Support |
| --- | --- | --- | --- |
| 1 | Open Issue Count | Basic backlog size. | `available_now` |
| 2 | Median Issue Age Hours | Better planning signal than average alone. | `new_view_required` |
| 3 | Issue Ack SLA Breach % | Shows how often teams fail to acknowledge issues on time. | `new_view_required` |
| 4 | Issue Close SLA Breach % | Measures unresolved delivery risk. | `new_view_required` |
| 5 | Incident Backlog by Impact | Prioritizes issues by number of impacted objects and incident flag. | `new_view_required` |
| 6 | Failure Cause Mix Trend | Explains what kind of remediation work is rising. | `available_now` |
| 7 | Backlog Inflow vs Outflow | Shows whether the team is burning down work or falling behind. | `new_view_required` |

### Keep / Replace Assessment
- Keep:
  - `eng_open_issues`
  - `eng_failed_runs_by_reason_30d`
- Replace:
  - `eng_pass_rate_pct_30d` is a weak planning metric by itself.
  - `mgmt_monitoring_health_score` is too executive and too indirect for PM use.
- Missing:
  - acknowledgement metrics
  - closure efficiency
  - incident severity / impact views
  - inflow vs outflow backlog logic

### New Metrics Needed
- `pm_issue_ack_breach_pct_7d`
  - Candidate formula: issues not acknowledged within SLA / new issues
  - Candidate sources: `dim_issue.issue_created_at`, `dim_issue.issue_acked_at`
- `pm_issue_close_breach_pct_30d`
  - Candidate formula: open issues older than SLA / open issues
  - Candidate sources: `dim_issue.issue_created_at`, `dim_issue.issue_closed_at`, `dim_issue.issue_current_status`
- `pm_backlog_flow_30d`
  - Candidate formula: issues created, closed, net backlog delta by day
  - Candidate sources: `dim_issue.issue_created_at`, `dim_issue.issue_closed_at`
- `pm_incident_impact_backlog`
  - Candidate formula: open incidents weighted by impacted objects and root-cause flag
  - Candidate sources: `dim_issue.is_incident`, `dim_issue.num_impacted_objects`, `dim_issue.is_root_cause`

## Persona 3: System Admin

### What This Role Decides
- Whether the Bigeye ingestion and reporting system is operationally healthy
- Whether failures are coming from platform conditions versus data issues
- Whether throughput and freshness are within expected ranges
- Whether interventions are needed in scheduling, compute, or orchestration

### Bad Outcomes To Prevent
- Stale reporting layers interpreted as data quality events
- Scheduler gaps or pipeline failures going unnoticed
- Sudden workload spikes overwhelming systems
- Lack of separation between platform failure and business data failure

### Questions This Role Needs Answered
1. Is the reporting layer fresh right now?
2. Are Bigeye-related pipelines succeeding consistently?
3. Is monitor execution volume stable and expected?
4. Are failure spikes caused by platform behavior or monitor logic?
5. Which objects or jobs are the current operational exceptions?

### Recommended Top Metrics
| Rank | Metric | Why It Matters | Current Support |
| --- | --- | --- | --- |
| 1 | Hours Since Load by Object | Freshness trust gate. | `available_now` |
| 2 | Pipeline Success Rate (30D) | More interpretable than raw status counts. | `new_view_required` |
| 3 | Pipeline Failure Burst Count | Detects clustering of operational instability. | `new_view_required` |
| 4 | Metric Runs per Minute (24H) | Throughput watch. | `available_now` |
| 5 | Runtime Failure Cause Mix | Separates failure modes operationally. | `available_now_partial` |
| 6 | Rows Scanned Throughput Trend | Helps spot cost/performance changes. | `available_now_partial` |
| 7 | Exception Queue | Consolidated table of stale objects, failing pipelines, and high-failure workspaces. | `new_view_required` |

### Keep / Replace Assessment
- Keep:
  - `dops_hours_since_load`
  - `eng_metric_runs_per_minute_24h`
  - `dops_pipeline_runs_by_status_30d`
- Replace:
  - `eng_open_issues` and `eng_issue_age_hours` belong more to remediation management than platform administration.
- Missing:
  - pipeline success rate
  - burst detection
  - consolidated operations queue
  - throughput plus freshness exception logic

### New Metrics Needed
- `sa_pipeline_success_rate_30d`
  - Candidate formula: successful runs / total runs by day and pipeline
  - Candidate sources: `analytics.pipeline_runs`
- `sa_pipeline_failure_burst_count_7d`
  - Candidate formula: count of hourly windows with failure count above threshold
  - Candidate sources: `analytics.pipeline_runs`
- `sa_operational_exception_queue`
  - Candidate logic: union of stale Bigeye objects, failing pipeline statuses, high workspace failure rate
  - Candidate sources: `analytics.bigeye_data_freshness`, `analytics.pipeline_runs`, `fact_metric_run`

## Persona 4: Engineering Senior

### What This Role Decides
- Where monitor reliability is weakest
- Whether the monitoring estate is becoming noisy, stale, or expensive
- Which datasets or teams need intervention
- Whether monitor design quality is improving

### Bad Outcomes To Prevent
- More monitors but worse signal quality
- Expensive monitor workloads without clear benefit
- Teams carrying stale or unused metrics
- High monitor churn masking design instability

### Questions This Role Needs Answered
1. Which datasets and workspaces are driving reliability problems?
2. Which monitor types or categories are most unstable?
3. Where are we carrying stale or never-run monitors?
4. Are monitor definitions changing too fast or too often?
5. Are we paying too much compute cost for low-value coverage?

### Recommended Top Metrics
| Rank | Metric | Why It Matters | Current Support |
| --- | --- | --- | --- |
| 1 | Dataset Failure Rate % | Core hotspot metric. | `available_now` |
| 2 | Failure Cause Mix by Category | More useful than cause mix alone. | `new_view_required` |
| 3 | Stale / Never-Run Monitor % | Quality of monitoring estate. | `new_view_required` |
| 4 | Monitor Change Churn (30D) | Measures config volatility. | `new_view_required` |
| 5 | Workspace P95 Rows Scanned | Cost pressure signal. | `available_now` |
| 6 | Delta Failed Metric Rate | Important for reconciliation coverage. | `available_now` |
| 7 | Monitor Design Standardization % | Template-backed or standardized metric usage. | `new_view_required` |

### Keep / Replace Assessment
- Keep:
  - `eng_dataset_failure_rate_pct_30d`
  - `eng_workspace_p95_rows_scanned_30d`
  - `eng_delta_failed_metric_rate_pct_30d`
- Replace:
  - generic pass rate should be secondary, not lead metric
  - generic failure reason trend is too broad without category/type context
- Missing:
  - metric churn from revision history
  - standardized-vs-custom monitor ratio
  - stale monitor percentage instead of raw bucket counts
  - failure by category / template / schedule

### New Metrics Needed
- `es_monitor_change_churn_30d`
  - Candidate formula: count of revisions per active metric over trailing 30 days
  - Candidate sources: `fact_metric_revision_history`, `dim_metric`
- `es_standardized_monitor_pct`
  - Candidate formula: metrics with template linkage or standard template usage / active metrics
  - Candidate sources: `dim_metric.metric_template_id`, `dim_template`
- `es_stale_monitor_pct`
  - Candidate formula: stale or never-run metrics / active metrics
  - Candidate sources: `dim_metric`, `fact_metric_run`
- `es_failure_by_metric_category_30d`
  - Candidate formula: failed runs by `metric_category` and `new_metric_category`
  - Candidate sources: `fact_metric_run`, `dim_metric`

## Persona 5: System Engineer

### What This Role Decides
- Whether monitors are configured correctly
- Whether specific columns, schedules, thresholds, and templates are producing useful results
- Whether technical implementation matches source-data reality
- Which metrics should be tuned, redeployed, linked, or retired

### Bad Outcomes To Prevent
- Monitor definitions disconnected from the correct columns or tables
- Frequent failures caused by poor configuration rather than actual data issues
- Low-value monitors consuming compute but producing little operational value
- Little visibility into how template, threshold, and profile logic are being used

### Questions This Role Needs Answered
1. Which columns and datasets have the most monitor coverage?
2. Which monitor definitions fail repeatedly after deployment?
3. Are thresholds, schedules, and categories aligned to actual runtime behavior?
4. Which monitors are custom, changed often, stale, or unused?
5. Which fields are profiled but not monitored, or monitored without profile context?

### Recommended Top Metrics
| Rank | Metric | Why It Matters | Current Support |
| --- | --- | --- | --- |
| 1 | RCT Column Metric Count | Direct view of column-level monitor concentration. | `available_now` |
| 2 | Linked Column Coverage % | Measures metrics with explicit column linkage versus only broad dataset linkage. | `new_view_required` |
| 3 | Monitor Failure Repeaters | Finds metrics repeatedly failing across runs. | `new_view_required` |
| 4 | Template Usage by Metric Type | Helps standardize implementation. | `new_view_required` |
| 5 | Threshold Configuration Mix | Shows bound/sensitivity distribution across active monitors. | `new_view_required` |
| 6 | Profiled-But-Unmonitored Fields | Connects `fact_column_profile` to missing monitor coverage. | `new_view_required` |
| 7 | Revision Hotspots | Shows monitor definitions undergoing repeated churn. | `new_view_required` |

### Keep / Replace Assessment
- Keep:
  - `gov_rct_column_metric_count`
- Replace:
  - daily runs and pass rate are useful context, but too generic to anchor the engineer dashboard.
  - freshness should remain as a trust widget, not a top metric.
- Missing:
  - linked column coverage
  - repeat-failure metrics
  - threshold and template analytics
  - profile-to-monitor coverage gap analysis

### New Metrics Needed
- `se_linked_column_coverage_pct`
  - Candidate formula: metrics with entries in `dim_linked_columns` / active metrics
  - Candidate sources: `dim_linked_columns`, `dim_metric`
- `se_monitor_repeat_failure_count_30d`
  - Candidate formula: metrics with failed runs above threshold in trailing 30 days
  - Candidate sources: `fact_metric_run`
- `se_template_usage_by_metric_type`
  - Candidate formula: count of active metrics by `metric_type`, template id, template name
  - Candidate sources: `dim_metric`, `dim_template`
- `se_profiled_unmonitored_field_count`
  - Candidate formula: profiled fields minus fields with metric coverage or linkage
  - Candidate sources: `fact_column_profile`, `dim_metric`, `dim_linked_columns`
- `se_threshold_configuration_mix`
  - Candidate formula: counts by `threshold_type`, `threshold_bound`, `threshold_sensitivity`
  - Candidate sources: `dim_metric`

## Cross-Persona Conclusions

### Metrics That Were Over-Reused
These metrics are useful, but too generic to anchor multiple persona dashboards:

- `eng_pass_rate_pct_30d`
- `eng_failed_runs_by_reason_30d`
- `dops_hours_since_load`
- `mgmt_monitoring_health_score`

### Metrics That Should Stay Shared
These should appear in multiple roles, but only as secondary context:

- freshness trust
- failure reason trend
- coverage trend
- workspace reliability

### Biggest Analytic Gaps
1. No lifecycle KPIs for issue acknowledgement and closure.
2. No monitor churn/change metrics from revision history.
3. No template standardization metrics.
4. No profile coverage versus monitor coverage metrics.
5. No linked-column or threshold configuration analytics.
6. No real workspace risk rollup.
7. No exception queue that combines freshness, pipeline, and reliability risk.

## Recommended Build Order

### Phase 1: Persona-Correct Core KPIs
Build first because these change dashboard quality materially:

1. `pm_backlog_flow_30d`
2. `pm_issue_ack_breach_pct_7d`
3. `sa_pipeline_success_rate_30d`
4. `it_workspace_risk_index`
5. `es_monitor_change_churn_30d`
6. `se_monitor_repeat_failure_count_30d`

### Phase 2: Monitor Design and Governance Analytics
Build next because they improve engineering and governance depth:

1. `es_standardized_monitor_pct`
2. `se_template_usage_by_metric_type`
3. `se_threshold_configuration_mix`
4. `se_linked_column_coverage_pct`
5. `it_governance_drift_rate_30d`

### Phase 3: Coverage Expansion Analytics
Build after the first two phases are validated:

1. `se_profiled_unmonitored_field_count`
2. `it_trusted_coverage_score`
3. `sa_operational_exception_queue`
4. `pm_incident_impact_backlog`

## Approval Questions
1. Which persona should drive the next build cycle first?
2. Are these role definitions accurate enough to commit KPI contracts?
3. Which of the proposed new metrics are mandatory for phase 1?
4. Which shared metrics should be demoted to supporting context only?
5. Should we formally retire the earlier persona dashboard mapping as phase-0 only?

## Recommended Next Step
After review approval, produce two implementation artifacts:

1. A KPI contract backlog for the `new_view_required` metrics.
2. A persona-specific dashboard redesign plan that uses current charts only as temporary placeholders.
