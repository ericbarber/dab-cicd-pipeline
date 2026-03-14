# Engineering Senior Soul

## Role Intent
The Engineering Senior is asking where monitor reliability is weakest, where technical debt is growing, and whether the monitoring estate is becoming more effective or simply larger and noisier.

## Analytic Requests
1. Show me which datasets and workspaces are driving reliability problems.
2. Show me whether monitor signal quality is improving over time.
3. Show me where staleness or non-running monitors are creating blind spots.
4. Show me whether failure patterns are concentrated in a few recurring causes.
5. Show me whether delta checks are stable enough to trust.
6. Show me where monitoring workload is becoming expensive.
7. Show me which monitors are changing too often and may need redesign.

## Decisions Supported
- where to focus engineering remediation
- whether monitor design standards need intervention
- where monitoring cost and signal quality are out of balance

## Reports Generated
- Dashboard: `superset/bigeye_bootstrap/dashboards/08_Bigeye_Pack_Persona_Engineering_Senior.yaml`
- Shared support:
  - `superset/bigeye_bootstrap/dashboards/02_Bigeye_Pack_Shared_Engineering_Quality_and_Reliability.yaml`

## Primary Charts That Answer The Request
- `superset/bigeye_bootstrap/charts/33_Bigeye_Pack_Persona_Engineering_Senior_Monitor_Change_Churn_30d.yaml`
- `superset/bigeye_bootstrap/charts/18_Bigeye_Pack_Shared_Engineering_Pass_Rate_Trend_30d.yaml`
- `superset/bigeye_bootstrap/charts/02_Bigeye_Pack_Shared_Engineering_Dataset_Failure_Rate.yaml`
- `superset/bigeye_bootstrap/charts/27_Bigeye_Pack_Shared_Engineering_Workspace_Failure_Rate_30d.yaml`
- `superset/bigeye_bootstrap/charts/13_Bigeye_Pack_Shared_Engineering_Metric_Staleness.yaml`
- `superset/bigeye_bootstrap/charts/15_Bigeye_Pack_Shared_Engineering_Delta_Reliability_30d.yaml`
- `superset/bigeye_bootstrap/charts/28_Bigeye_Pack_Shared_Engineering_Workspace_P95_Rows_Scanned_30d.yaml`

## Review Standard
This dashboard is successful only if an Engineering Senior can answer: "Are we improving monitoring quality, or just increasing monitoring volume and noise?"
