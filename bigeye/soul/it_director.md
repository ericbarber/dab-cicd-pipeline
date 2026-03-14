# IT Director Soul

## Role Intent
The IT Director is not asking for monitor detail first. This role is asking whether Bigeye is producing trusted enterprise control coverage and whether leadership should intervene, invest, or hold course.

## Analytic Requests
1. Show me whether our monitoring program is increasing trusted coverage on important datasets.
2. Show me whether the Bigeye program is healthy enough to rely on operationally.
3. Show me where enterprise monitoring risk is concentrated.
4. Show me whether muted controls or governance drift are hiding risk from leadership.
5. Show me whether the reporting layer is current before I trust the dashboards.
6. Show me whether coverage growth reflects real control value, not just more configured monitors.
7. Show me whether the program is improving month over month.

## Decisions Supported
- whether to expand or constrain monitoring investment
- whether executive escalation is needed for governance or reliability
- whether leadership can trust the reporting system for operational review

## Reports Generated
- Dashboard: `superset/bigeye_bootstrap/dashboards/05_Bigeye_Pack_Persona_IT_Director.yaml`
- Shared support:
  - `superset/bigeye_bootstrap/dashboards/01_Bigeye_Pack_Shared_Management_Coverage_and_Health.yaml`
  - `superset/bigeye_bootstrap/dashboards/03_Bigeye_Pack_Shared_Governance_and_Control_Coverage.yaml`
  - `superset/bigeye_bootstrap/dashboards/04_Bigeye_Pack_Shared_DataOps_Freshness_and_Pipeline_Stability.yaml`

## Primary Charts That Answer The Request
- `superset/bigeye_bootstrap/charts/17_Bigeye_Pack_Shared_Management_Monitoring_Footprint.yaml`
- `superset/bigeye_bootstrap/charts/21_Bigeye_Pack_Shared_Management_Health_Trend_Monthly.yaml`
- `superset/bigeye_bootstrap/charts/04_Bigeye_Pack_Shared_Management_Workspace_Coverage.yaml`
- `superset/bigeye_bootstrap/charts/26_Bigeye_Pack_Shared_Management_Billable_Run_Coverage_Latest_Month.yaml`
- `superset/bigeye_bootstrap/charts/27_Bigeye_Pack_Shared_Engineering_Workspace_Failure_Rate_30d.yaml`
- `superset/bigeye_bootstrap/charts/07_Bigeye_Pack_Shared_Governance_Ownership_and_Mute_Posture.yaml`
- `superset/bigeye_bootstrap/charts/09_Bigeye_Pack_Shared_DataOps_Freshness_by_Object.yaml`

## Review Standard
This dashboard is successful only if an IT Director can answer: "Is Bigeye improving trusted monitoring coverage without increasing hidden operational risk?"
