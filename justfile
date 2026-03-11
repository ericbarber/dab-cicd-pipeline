set shell := ["bash", "-eu", "-o", "pipefail", "-c"]

default:
  @just --list

bi-up:
  docker compose up -d postgres bi-seed superset

bi-down:
  docker compose down -v

bi-reset: bi-down bi-up

bi-verify:
  python3 tools/verify_superset_bootstrap.py

bi-smoke: bi-up bi-verify
  @echo "Dashboard URL: http://localhost:8090/superset/dashboard/1/"

pipeline-demo-report:
  docker compose exec -T postgres psql -U pipeline -d pipeline -f /tools/demo_pipeline_checks.sql

connector-up:
  docker compose up -d postgres bi-seed keycloak mock-api airflow

connector-run:
  docker compose exec -T airflow python /workspace/src/jobs/api_connector_ingest.py --since-days 3

connector-check:
  docker compose exec -T postgres psql -U pipeline -d pipeline -c "select count(*) as connector_events from analytics.connector_events;"
  docker compose exec -T postgres psql -U pipeline -d pipeline -c "select pipeline_name, status, started_at, rows_in_batch from analytics.pipeline_runs where pipeline_name='service_account_connector_pipeline' order by started_at desc limit 5;"

connector-demo: connector-up connector-run connector-check
