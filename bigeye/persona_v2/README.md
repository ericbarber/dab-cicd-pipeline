# Bigeye Persona Redesign v2

This directory is the source of truth for the report redesign.

Purpose:
- replace the current chart-first package with a persona-first analysis package
- define decision models before dashboard layout
- separate legacy assets from the redesign until v2 is approved

Design rules:
- every dashboard section must answer an explicit persona decision
- every metric must have a contract, threshold posture, and action expectation
- every persona package includes a primary dashboard, an appendix dashboard, a scorecard view, and a narrative summary
- shared assets are allowed only when they support multiple personas without diluting the decision context
- no filler charts, duplicated trend lines, or generic KPI counts without action value

Lifecycle:
1. approve persona v2 contracts
2. implement KPI contracts in `bigeye/kpi_contracts_v2.yaml`
3. build new `analytics.bigeye_v2_*` views
4. replace blueprint assets in `superset/bigeye_bootstrap_v2/` with importable Superset YAML
5. retire legacy persona dashboards only after v2 review sign-off
