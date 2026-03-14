# System Engineer Soul

## Role Intent
The System Engineer is asking which monitors are failing repeatedly, which runtime patterns look unhealthy, and whether monitor-to-column coverage is aligned to the real data model.

## Analytic Requests
1. Show me the current mix of monitor execution outcomes.
2. Show me whether runtime cadence has gaps or bursts.
3. Show me which failure reasons are repeating.
4. Show me which datasets are producing the most repeated failure behavior.
5. Show me which monitors are stale or inactive.
6. Show me which source columns actually carry monitoring coverage.
7. Show me whether the reporting layer is fresh before I debug a supposed runtime issue.

## Decisions Supported
- which monitors need immediate debugging or redesign
- whether a defect is runtime, modeling, or freshness related
- whether source-column coverage is aligned to implementation expectations

## Reports Generated
- Dashboard: `superset/bigeye_bootstrap/dashboards/09_Bigeye_Pack_Persona_System_Engineer.yaml`
- Shared support:
  - `superset/bigeye_bootstrap/dashboards/02_Bigeye_Pack_Shared_Engineering_Quality_and_Reliability.yaml`
  - `superset/bigeye_bootstrap/dashboards/03_Bigeye_Pack_Shared_Governance_and_Control_Coverage.yaml`
  - `superset/bigeye_bootstrap/dashboards/04_Bigeye_Pack_Shared_DataOps_Freshness_and_Pipeline_Stability.yaml`

## Primary Charts That Answer The Request
- `superset/bigeye_bootstrap/charts/34_Bigeye_Pack_Persona_System_Engineer_Monitor_Repeat_Failure_30d.yaml`
- `superset/bigeye_bootstrap/charts/01_Bigeye_Pack_Shared_Engineering_Daily_Run_Status.yaml`
- `superset/bigeye_bootstrap/charts/24_Bigeye_Pack_Shared_Engineering_Run_Volume_Minute_24h.yaml`
- `superset/bigeye_bootstrap/charts/23_Bigeye_Pack_Shared_Engineering_Failure_Reason_Trend_30d.yaml`
- `superset/bigeye_bootstrap/charts/02_Bigeye_Pack_Shared_Engineering_Dataset_Failure_Rate.yaml`
- `superset/bigeye_bootstrap/charts/13_Bigeye_Pack_Shared_Engineering_Metric_Staleness.yaml`
- `superset/bigeye_bootstrap/charts/25_Bigeye_Pack_Shared_Governance_RCT_Column_Profile.yaml`
- `superset/bigeye_bootstrap/charts/09_Bigeye_Pack_Shared_DataOps_Freshness_by_Object.yaml`

## Review Standard
This dashboard is successful only if a System Engineer can answer: "Which monitors need action now, and can I trust the data I am using to debug them?"
