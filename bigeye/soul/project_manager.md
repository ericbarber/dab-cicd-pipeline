# Project Manager Soul

## Role Intent
The Project Manager is asking how much delivery risk is being created by data-quality issues, whether the backlog is controlled, and whether teams are responding fast enough to protect delivery commitments.

## Analytic Requests
1. Show me how much unresolved quality work exists right now.
2. Show me whether the backlog is getting older or younger.
3. Show me whether issue inflow is outpacing closure.
4. Show me whether teams acknowledge issues within the operating target.
5. Show me which failure types are driving the most planning disruption.
6. Show me whether reliability is improving enough to reduce delivery drag.
7. Show me enough summary context to escalate quality risk to leadership when needed.

## Decisions Supported
- whether sprint or milestone plans are at risk
- whether backlog intervention or coordination is needed
- whether issue-response behavior is acceptable

## Reports Generated
- Dashboard: `superset/bigeye_bootstrap/dashboards/06_Bigeye_Pack_Persona_Project_Manager.yaml`
- Shared support:
  - `superset/bigeye_bootstrap/dashboards/02_Bigeye_Pack_Shared_Engineering_Quality_and_Reliability.yaml`
  - `superset/bigeye_bootstrap/dashboards/01_Bigeye_Pack_Shared_Management_Coverage_and_Health.yaml`

## Primary Charts That Answer The Request
- `superset/bigeye_bootstrap/charts/29_Bigeye_Pack_Persona_Project_Manager_Backlog_Flow_30d.yaml`
- `superset/bigeye_bootstrap/charts/30_Bigeye_Pack_Persona_Project_Manager_Issue_Ack_Breach_7d.yaml`
- `superset/bigeye_bootstrap/charts/03_Bigeye_Pack_Shared_Engineering_Open_Issues.yaml`
- `superset/bigeye_bootstrap/charts/14_Bigeye_Pack_Shared_Engineering_Issue_Aging.yaml`
- `superset/bigeye_bootstrap/charts/23_Bigeye_Pack_Shared_Engineering_Failure_Reason_Trend_30d.yaml`
- `superset/bigeye_bootstrap/charts/18_Bigeye_Pack_Shared_Engineering_Pass_Rate_Trend_30d.yaml`
- `superset/bigeye_bootstrap/charts/19_Bigeye_Pack_Shared_Management_Coverage_Trend_Visual.yaml`

## Review Standard
This dashboard is successful only if a Project Manager can answer: "Is quality work under control, and is it threatening current delivery commitments?"
