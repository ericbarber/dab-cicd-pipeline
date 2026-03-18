set shell := ["bash", "-eu", "-o", "pipefail", "-c"]

default:
  @just --list

superset-down:
  docker compose down

superset-up:
  docker compose up -d postgres analytics-init superset

superset-reset:
  docker compose down -v

legacy-demo-clean: bigeye-postgres-up
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/remove_legacy_demo_assets.sql

pipeline-demo-report:
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/demo_pipeline_checks.sql

bigeye-postgres-up:
  docker compose up -d postgres
  for i in {1..30}; do if docker compose exec -T postgres pg_isready -U pipeline -d pipeline >/dev/null 2>&1; then exit 0; fi; sleep 2; done; echo "postgres did not become ready" >&2; exit 1

connector-up:
  docker compose up -d postgres analytics-init keycloak mock-api airflow

connector-run:
  docker compose exec -T airflow python /workspace/src/jobs/api_connector_ingest.py --since-days 3

connector-check:
  docker compose exec -T postgres psql -U pipeline -d pipeline -c "select count(*) as connector_events from analytics.connector_events;"
  docker compose exec -T postgres psql -U pipeline -d pipeline -c "select pipeline_name, status, started_at, rows_in_batch from analytics.pipeline_runs where pipeline_name='service_account_connector_pipeline' order by started_at desc limit 5;"

connector-demo: connector-up connector-run connector-check

bigeye-install:
  if [ -x .venv/bin/python ]; then .venv/bin/python -m pip install -r bigeye/requirements.txt; else python3 -m pip install -r bigeye/requirements.txt; fi

bigeye-ingest: bigeye-install bigeye-postgres-up
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; set -a; [ -f bigeye/.env ] && source bigeye/.env; set +a; $PY src/jobs/bigeye_share_ingest.py

bigeye-conn-test: bigeye-install
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; set -a; [ -f bigeye/.env ] && source bigeye/.env; set +a; $PY tools/bigeye_conn_test.py

bigeye-profile: bigeye-install
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; set -a; [ -f bigeye/.env ] && source bigeye/.env; set +a; $PY tools/bigeye_share_profile.py

bigeye-schema-review: bigeye-install
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; set -a; [ -f bigeye/.env ] && source bigeye/.env; set +a; $PY tools/bigeye_schema_review.py

bigeye-report-catalog: bigeye-install
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; set -a; [ -f bigeye/.env ] && source bigeye/.env; set +a; $PY tools/bigeye_report_catalog.py --include-pipeline-runs

bigeye-review-playbook:
  @echo "Open: bigeye/report_review_playbook.md"
  @echo "Template: bigeye/report_review_template.md"
  @echo "KPI CR: bigeye/kpi_change_request_template.md"

bigeye-soul-validate: bigeye-install
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/bigeye_soul_validate.py

bigeye-describe:
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/bigeye_descriptions.sql

bigeye-report-engineering: bigeye-postgres-up
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/bigeye_engineering_report.sql

bigeye-report-management: bigeye-postgres-up
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/bigeye_management_report.sql

bigeye-report-governance: bigeye-postgres-up
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/bigeye_governance_report.sql

bigeye-report-dataops: bigeye-postgres-up
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/bigeye_dataops_report.sql

bigeye-report-persona-phase1: bigeye-postgres-up
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/bigeye_persona_phase1_report.sql

bigeye-kpi-validate: bigeye-postgres-up
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/bigeye_kpi_validation.sql

bigeye-report-pack: bigeye-soul-validate bigeye-report-engineering bigeye-report-management bigeye-report-governance bigeye-report-dataops bigeye-report-persona-phase1

bigeye-superset-publish: bigeye-soul-validate
  docker compose up -d superset
  docker compose exec -T superset superset import-directory -o -f /app/superset_bigeye

bigeye-dashboard-refresh:
  just bigeye-ingest
  just bigeye-describe
  just bigeye-kpi-validate
  just bigeye-report-pack
  just bigeye-superset-publish

bigeye-persona-refresh: bigeye-dashboard-refresh
  @echo "Published core and persona Bigeye dashboards to Superset."

bigeye-reporting-refresh-local:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; set -a; [ -f bigeye/.env ] && source bigeye/.env; set +a; $PY src/jobs/bigeye_share_ingest.py --reporting-only --pipeline-name bigeye_reporting_refresh

bigeye-dashboard-refresh-local:
  just bigeye-reporting-refresh-local
  just bigeye-describe
  just bigeye-kpi-validate
  just bigeye-report-pack
  just bigeye-superset-publish

bigeye-persona-refresh-local: bigeye-dashboard-refresh-local
  @echo "Rebuilt local Bigeye reporting views and published core and persona dashboards."

bigeye-demo:
  just bigeye-conn-test
  just bigeye-ingest
  just bigeye-report-pack
  just bigeye-superset-publish

persona-install:
  if [ -x .venv/bin/python ]; then .venv/bin/python -m pip install -r persona_tool/requirements.txt; else python3 -m pip install -r persona_tool/requirements.txt; fi

persona-list:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/persona_revision_cli.py list

persona-show persona_id:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/persona_revision_cli.py show --persona-id "{{persona_id}}"

persona-history persona_id:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/persona_revision_cli.py history --persona-id "{{persona_id}}"

persona-pending:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/persona_revision_cli.py pending

persona-promotable:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/persona_revision_cli.py promotable

persona-revise persona_id author summary mutation:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/persona_revision_cli.py revise --persona-id "{{persona_id}}" --author "{{author}}" --summary "{{summary}}" --set '{{mutation}}'

persona-approve persona_id revision_id reviewer:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/persona_revision_cli.py approve --persona-id "{{persona_id}}" --revision-id "{{revision_id}}" --reviewer "{{reviewer}}"

persona-reject persona_id revision_id reviewer:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/persona_revision_cli.py reject --persona-id "{{persona_id}}" --revision-id "{{revision_id}}" --reviewer "{{reviewer}}"

persona-promote persona_id revision_id promoter:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/persona_revision_cli.py promote --persona-id "{{persona_id}}" --revision-id "{{revision_id}}" --promoter "{{promoter}}"

persona-demo:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/persona_demo.py

persona-api-local: persona-install
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; PYTHONPATH=. $PY -m uvicorn src.persona_tool_api:app --host 0.0.0.0 --port 8081 --reload

persona-seed-store: persona-install
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/persona_seed_store.py

bigeye-v2-validate:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/bigeye_v2_validate.py

bigeye-v2-sql-check:
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/bigeye_v2_sql_contract_check.py

bigeye-v2-report-phase1: bigeye-postgres-up
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/bigeye_v2_phase1_report.sql

bigeye-v2-report-pack: bigeye-postgres-up
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/bigeye_v2_report_pack.sql

bigeye-v2-superset-publish:
  docker compose up -d superset
  docker compose exec -T superset superset import-directory -o -f /app/superset_bigeye_v2

bigeye-value-stability-sql-check: bigeye-postgres-up
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi; $PY tools/bigeye_value_stability_sql_check.py

bigeye-value-stability-report: bigeye-postgres-up
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/bigeye_value_stability_report.sql

bigeye-value-stability-superset-publish:
  docker compose up -d superset
  docker compose exec -T superset superset import-directory -o -f /app/superset_bigeye_value

bigeye-value-stability-refresh-local:
  just bigeye-reporting-refresh-local
  just bigeye-value-stability-sql-check
  just bigeye-value-stability-report
  just bigeye-value-stability-superset-publish

bigeye-v2-review:
  @echo "V2 persona contracts: bigeye/persona_v2/"
  @echo "V2 KPI contracts: bigeye/kpi_contracts_v2.yaml"
  @echo "V2 Superset scaffold: superset/bigeye_bootstrap_v2/"
  @echo "V2 Superset import package: superset/bigeye_bootstrap_v2_import/"
  @echo "V2 primary dashboards: all five personas"
  @echo "V2 appendix dashboards: it_director, project_manager, engineering_senior"
  @echo "Run: just bigeye-v2-validate"
