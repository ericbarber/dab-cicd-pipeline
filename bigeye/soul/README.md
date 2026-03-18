# Bigeye Persona Soul

## Purpose
This directory captures the original analytic intent behind the persona dashboards. It remains the authored request baseline for persona editing, while the supported dashboard package now lives under `bigeye/persona_v2/` and `superset/bigeye_bootstrap_v2_import/`.

## Files
- `it_director.md`
- `project_manager.md`
- `system_admin.md`
- `engineering_senior.md`
- `system_engineer.md`

## Machine-Readable Files
- `index.yaml`
- `report_generation_rules.yaml`
- `report_generation_checklist.md`
- `it_director.yaml`
- `project_manager.yaml`
- `system_admin.yaml`
- `engineering_senior.yaml`
- `system_engineer.yaml`

## How To Use This Directory
1. Start with the persona file.
2. Read the analytic requests in first-person business language.
3. Use the request list to evaluate whether the current v2 dashboard still answers the original need.
4. Use the YAML contracts when generating or revising persona requirements.
5. Use `bigeye/persona_v2/` for the supported dashboard contract and publish surface.

## Relationship To Other Artifacts
- Supported persona package: `bigeye/persona_v2/index.yaml`
- Supported metric contracts: `bigeye/kpi_contracts_v2.yaml`
- Persona review: `bigeye/persona_metric_deep_review.md`
- YAML request contracts: `bigeye/soul/index.yaml`
- Supported publish bundle: `superset/bigeye_bootstrap_v2_import/`
