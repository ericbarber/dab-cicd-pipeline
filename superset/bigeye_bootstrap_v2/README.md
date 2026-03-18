# Bigeye Superset Bootstrap v2

This package is the redesign workspace for the next-generation Bigeye dashboards.

Current status:
- blueprint only
- not yet safe to import as a production package
- semantic layer views in `analytics.bigeye_v2_*` must exist first

Structure:
- `datasets/PostgreSQL/view_contracts.yaml`: semantic view inventory expected by v2
- `charts/chart_family_catalog.yaml`: approved chart families and usage rules
- `dashboards/*.yaml`: dashboard blueprints for each persona package

Build order:
1. approve persona contracts in `bigeye/persona_v2/`
2. implement KPI contracts in `bigeye/kpi_contracts_v2.yaml`
3. build `analytics.bigeye_v2_*` views
4. convert dashboard blueprints into importable Superset YAML exports
5. publish v2 package alongside legacy for review
