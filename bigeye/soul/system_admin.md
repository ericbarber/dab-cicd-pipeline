# System Admin Soul

## Role Intent
The System Admin is asking whether the Bigeye ingestion and reporting system is operationally healthy, current, and stable enough to support downstream users.

## Analytic Requests
1. Show me whether the reporting layer is fresh right now.
2. Show me whether Bigeye-related pipelines are succeeding consistently.
3. Show me whether workload volume is stable or bursty.
4. Show me whether failures are operational or data-quality driven.
5. Show me where the current exceptions are.
6. Show me which objects or jobs need intervention first.
7. Show me enough context to separate stale data from real monitoring defects.

## Decisions Supported
- whether to intervene in orchestration, scheduling, or pipeline operations
- whether to escalate infrastructure or freshness incidents
- whether current dashboards are trustworthy for stakeholders

## Reports Generated
- Dashboard: `superset/bigeye_bootstrap/dashboards/07_Bigeye_Pack_Persona_System_Admin.yaml`
- Shared support:
  - `superset/bigeye_bootstrap/dashboards/04_Bigeye_Pack_Shared_DataOps_Freshness_and_Pipeline_Stability.yaml`
  - `superset/bigeye_bootstrap/dashboards/02_Bigeye_Pack_Shared_Engineering_Quality_and_Reliability.yaml`

## Primary Charts That Answer The Request
- `superset/bigeye_bootstrap/charts/31_Bigeye_Pack_Persona_System_Admin_Pipeline_Success_Rate_30d.yaml`
- `superset/bigeye_bootstrap/charts/09_Bigeye_Pack_Shared_DataOps_Freshness_by_Object.yaml`
- `superset/bigeye_bootstrap/charts/22_Bigeye_Pack_Shared_DataOps_Pipeline_Status_Trend_30d.yaml`
- `superset/bigeye_bootstrap/charts/24_Bigeye_Pack_Shared_Engineering_Run_Volume_Minute_24h.yaml`
- `superset/bigeye_bootstrap/charts/23_Bigeye_Pack_Shared_Engineering_Failure_Reason_Trend_30d.yaml`
- `superset/bigeye_bootstrap/charts/11_Bigeye_Pack_Shared_DataOps_Pipeline_Run_Audit.yaml`
- `superset/bigeye_bootstrap/charts/27_Bigeye_Pack_Shared_Engineering_Workspace_Failure_Rate_30d.yaml`

## Review Standard
This dashboard is successful only if a System Admin can answer: "Is the Bigeye reporting system current, stable, and safe to rely on right now?"
