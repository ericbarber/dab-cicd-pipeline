# Databricks Asset Bundles CI/CD Pipeline (Local OSS Development)

Reusable platform for developing and testing CI/CD workflows for Databricks Asset Bundles (DABs) before Azure access is available.

## Goal

Build and validate the pipeline architecture locally with open-source services that closely map to Azure counterparts, then promote to Azure Databricks when environments are ready.

## Local Architecture

- `GitHub Actions`: CI/CD orchestration and policy gates
- `Apache Spark`: data processing engine (Databricks compute analogue)
- `MinIO`: object storage for bronze/silver/gold-style lakehouse zones
- `PostgreSQL`: metadata, staging, and operational store
- `Airflow`: pipeline orchestration for integration tests and scheduled flows

### Service Ports

- `MinIO API`: `9000`
- `MinIO Console`: `9001`
- `PostgreSQL`: `5432`
- `Spark Master`: `7077`
- `Spark Master UI`: `8080`
- `Spark Worker UI`: `8081`
- `Airflow UI`: `8088`
- `Superset UI`: `8090`

## Azure to OSS Mapping

- `Azure Databricks` -> `Apache Spark`
- `ADLS Gen2 / Blob Storage` -> `MinIO`
- `Azure SQL / Synapse SQL` -> `PostgreSQL`
- `Azure Data Factory` -> `Airflow`
- `Azure Key Vault` -> `GitHub Secrets` (dev) and later secret manager integration

## Repository Organization

Recommended structure for this project:

```text
.
├── .github/
│   └── workflows/               # CI/CD workflows (validate, test, deploy)
├── airflow/
│   ├── dags/                    # Airflow DAG definitions
│   ├── logs/                    # Airflow logs (local)
│   └── plugins/                 # Airflow plugins/hooks
├── bundles/
│   ├── analytics/               # Example Databricks bundle
│   └── shared/                  # Shared bundle artifacts/modules
├── src/
│   ├── jobs/                    # PySpark jobs
│   ├── sql/                     # SQL transformations
│   ├── tests/                   # Unit and integration tests
│   └── wheels/                  # Python module entry points for wheel-task emulation
├── notebooks/                   # Local notebook_task emulation scripts
├── tools/
│   └── dab_local_adapter.py     # Local DAB contract validator/runner
├── workspace/                   # Mounted dev workspace for Spark/Airflow
├── databricks.yml               # Bundle root config (or per-bundle configs)
├── docker-compose.yml           # Local OSS platform
└── README.md
```

## Quick Start

1. Start the local stack:

```bash
docker compose up -d
```

2. Open local tools:
- MinIO Console: `http://localhost:9001`
- Airflow UI: `http://localhost:8088`
- Spark Master UI: `http://localhost:8080`
- Superset UI: `http://localhost:8090`

3. Stop the stack:

```bash
docker compose down
```

To remove persistent local data:

```bash
docker compose down -v
```

## Included Starters

- GitHub Actions workflow: `.github/workflows/local-ci.yml`
- Airflow DAG: `airflow/dags/sample_spark_minio_dag.py`
- Sample Spark ETL job: `src/jobs/sample_etl.py`
- Sample notebook task script: `notebooks/sample_notebook.py`
- Sample wheel task entry-point: `src/wheels/sample_entry.py`
- Databricks bundle root config: `databricks.yml`
- Sample bundle resource: `bundles/analytics/pipeline.yml`
- Local DAB adapter: `tools/dab_local_adapter.py`

Before deploying to a real workspace, replace placeholder hosts in `databricks.yml` and add production `run_as` settings for your Databricks service principal.

## CI/CD Starter Behavior

- `validate-config` job:
  - validates `docker-compose.yml`
  - validates bundle YAML syntax
  - runs `python tools/dab_local_adapter.py --target dev-local validate`
- `local-integration-smoke` job:
  - starts MinIO + Spark services
  - runs `python tools/dab_local_adapter.py --target dev-local run --job sample_pipeline`
  - runs `python tools/dab_local_adapter.py --target dev-local run --job adapter_task_matrix`
  - confirms output files are produced

The workflow file is ready to run on `push`, `pull_request`, and `workflow_dispatch`.

## Local DAB Adapter

Use the local adapter to mimic DAB behavior without Databricks access:

```bash
# Validate bundle contract and task graph
python tools/dab_local_adapter.py --target dev-local validate

# Preview execution commands only
python tools/dab_local_adapter.py --target dev-local run --dry-run

# Execute a specific job through docker compose spark
python tools/dab_local_adapter.py --target dev-local run --job sample_pipeline
```

Current supported task types:
- `spark_python_task`
- `notebook_task` (repo-local Python script emulation)
- `python_wheel_task` (module-entry emulation via `python -m`)

## Airflow Starter Behavior

- DAG id: `sample_spark_minio_pipeline`
- Task 1: create MinIO bucket `lakehouse` (if missing)
- Task 2: ensure incremental pipeline tables exist in PostgreSQL
- Task 3: run watermark-based incremental Spark load into `analytics.fact_entity_events`
- Task 4: validate no duplicate business keys and latest run success in `analytics.pipeline_runs`

Note: the DAG uses Docker network `dab-cicd-pipeline_default`. If your compose project name differs, update the `network_mode` in the DAG file.

### Incremental Load Controls (DAG run config)

Use Airflow `dag_run.conf` to demo refresh and load resilience:

- `backfill_days`: integer window size ending at `{{ ds }}` (default `1`)
- `simulate_failure`: `true|false` to force a post-extract failure (default `false`)

Example config payload in Airflow UI:

```json
{
  "backfill_days": 7,
  "simulate_failure": false
}
```

Pipeline ops tables:
- watermark state: `analytics.pipeline_watermarks`
- run audit: `analytics.pipeline_runs`
- idempotent target: `analytics.fact_entity_events`

One-command pipeline ops report:

```bash
just pipeline-demo-report
```

This prints:
- watermark progression
- failed vs successful run counts (last 30 days)
- duplicate business-key check on `analytics.fact_entity_events`

## Superset Runtime

The previous proof-of-concept bootstrap that seeded synthetic `analytics.gold_daily_kpis`
and auto-published `Executive Pipeline Pulse` has been removed.

Superset now starts clean. Publish only the Bigeye assets you actually want:

```bash
just superset-up
just bigeye-superset-publish
just bigeye-v2-superset-publish
just bigeye-value-stability-superset-publish
```

Access Superset at `http://localhost:8090` with:
- username: `admin`
- password: `admin`

If you previously ran the proof-of-concept dashboard stack, clear old container state before reviewing
real Bigeye assets:

```bash
just superset-down
just superset-up
```

`just superset-down` preserves volumes.
If you need a destructive reset of local Superset and Postgres state, use:

```bash
just superset-reset
just superset-up
```

If you want to surgically remove the legacy demo artifacts from an existing runtime without wiping
your Bigeye data, run:

```bash
just legacy-demo-clean
```

## Development Workflow

1. Build data logic in `src/jobs` and `src/sql`.
2. Run local integration via Airflow + Spark + MinIO or with `python tools/dab_local_adapter.py --target dev-local run`.
3. Add tests in `src/tests` and run in CI.
4. Validate DAB contracts with `python tools/dab_local_adapter.py --target dev-local validate`.
5. Promote the same pipeline structure to Azure when access becomes available.

## Service Account Connector Demo (AAD Analogue)

Identity and API mapping:
- `Azure AD / Entra ID` -> `Keycloak`
- `Service Principal` -> `Keycloak confidential client with service account`
- `Protected API` -> `mock-api` with token introspection

Preconfigured local identity assets:
- realm: `local-pipeline`
- connector client id/secret: `connector-client` / `connector-secret`
- API introspection client id/secret: `mock-api` / `mock-api-secret`

Run end-to-end demo:

```bash
just connector-demo
```

What `connector-demo` does:
1. starts `postgres`, `analytics-init`, `keycloak`, `mock-api`, and `airflow`
2. obtains OAuth2 `client_credentials` token from Keycloak
3. calls protected `mock-api` endpoint with bearer token
4. upserts API payload into `analytics.connector_events`
5. writes run audit row to `analytics.pipeline_runs`

Useful local URLs:
- Keycloak: `http://localhost:8091`
- Mock API health: `http://localhost:8092/health`

Airflow DAG for this demo:
- DAG id: `service_account_connector_pipeline`
- run config example:

```json
{
  "since_days": 3
}
```

CI smoke coverage:
- workflow job: `connector-auth-smoke`
- verifies:
  - mock API protected endpoint is reachable
  - connector ingest writes rows to `analytics.connector_events`
  - latest connector run in `analytics.pipeline_runs` is `success`

## Bigeye Share Ingestion and Reporting

Use this to ingest your Snowflake-shared Bigeye data model into local Postgres and generate report packs for engineering and management.

1. Create and populate env vars (never commit secrets):

```bash
cp bigeye/.env.example bigeye/.env
# edit bigeye/.env with your Snowflake + Bigeye credentials
set -a; source bigeye/.env; set +a
```

For Snowflake connectivity, you can now use either:
- `SNOWFLAKE_HOST` (preferred, accepts full URL like `https://<account>.snowflakecomputing.com`)
- or `SNOWFLAKE_ACCOUNT` (fallback if host is not set)

2. Ensure local Postgres is running:

```bash
docker compose up -d postgres
```

3. Install Bigeye connector dependencies (one-time per environment):

```bash
just bigeye-install
```

4. Test Snowflake connectivity and object visibility:

```bash
just bigeye-conn-test
```

5. Profile all accessible Bigeye share objects (recommended before report design):

```bash
just bigeye-profile
```

Profiler outputs:
- `bigeye/output/bigeye_share_profile.json`
- `bigeye/output/bigeye_share_profile.md`

The profile includes:
- full object inventory (tables/views) with column counts and row counts
- time coverage windows per object
- status distributions (for status-bearing objects)
- join-key map across objects for reliable semantic modeling
- report-pack recommendations based on discovered assets

5b. Generate report opportunity catalog and relationship map:

```bash
just bigeye-report-catalog
```

Catalog outputs:
- `bigeye/output/report_opportunities.json`
- `bigeye/output/report_opportunities.md`

Catalog contents:
- asset inventory with row counts, key columns, and time columns
- relationship map derived from shared key fields
- ranked report opportunity matrix with readiness/freshness scoring
- prioritized next-build queue

5c. Generate complete Snowflake schema review and column catalog template:

```bash
just bigeye-schema-review
```

Schema-review outputs (for `BIGEYE.SUNDT` by default):
- `bigeye/output/sundt_schema_review.json`
- `bigeye/output/sundt_schema_review.md`
- `bigeye/output/sundt_column_catalog_template.csv`

Use the CSV as the catalog-ready file for human-readable titles/descriptions and data stewardship fields.

6. Ingest Bigeye share objects:

```bash
just bigeye-ingest
```

6b. Apply table/view descriptions in Postgres metadata:

```bash
just bigeye-describe
```

7. Run report packs:

```bash
just bigeye-report-engineering
just bigeye-report-management
just bigeye-report-governance
just bigeye-report-dataops
```

Or run both:

```bash
just bigeye-report-pack
```

KPI quality gates:

```bash
just bigeye-kpi-validate
```

KPI dictionary template:
- `bigeye/kpi_dictionary.yaml`
- `bigeye/report_user_guide.md` (metric interpretation and usage guide)
- `bigeye/report_review_playbook.md` (methodical report review workflow)
- `bigeye/report_review_template.md` (stakeholder review notes)
- `bigeye/kpi_change_request_template.md` (KPI add/change/deprecate request)
- `bigeye/soul/index.yaml` (source-of-truth persona request contracts)
- `bigeye/soul/report_generation_rules.yaml` (source-of-truth report generation rules)
- `bigeye/soul/report_generation_checklist.md` (review checklist for generated reports)

Playbook helper:

```bash
just bigeye-review-playbook
```

Soul contract validator:

```bash
just bigeye-soul-validate
```

The Bigeye report and publish flows now run soul-contract validation automatically before SQL report generation and before Superset import, so request-to-report drift is caught before reporting assets are rebuilt or published.

8. Publish Bigeye dashboards to Superset:

```bash
just bigeye-superset-publish
```

Operator refresh workflows:

```bash
# Full Snowflake ingest, reporting rebuild, validation, and publish
just bigeye-dashboard-refresh

# Local reporting rebuild from already ingested data, validation, and publish
just bigeye-dashboard-refresh-local
```

The refresh workflows include:
- soul-contract validation
- SQL report pack rebuild
- Superset publish

Published dashboard titles:
- `Bigeye Pack 01 | Shared | Management Coverage and Health`
- `Bigeye Pack 02 | Shared | Engineering Quality and Reliability`
- `Bigeye Pack 03 | Shared | Governance and Control Coverage`
- `Bigeye Pack 04 | Shared | DataOps Freshness and Pipeline Stability`
- `Bigeye Pack 05 | Persona | IT Director`
- `Bigeye Pack 06 | Persona | Project Manager`
- `Bigeye Pack 07 | Persona | System Admin`
- `Bigeye Pack 08 | Persona | Engineering Senior`
- `Bigeye Pack 09 | Persona | System Engineer`

Bigeye report generation source of truth:
- stakeholder request contracts: `bigeye/soul/index.yaml`
- persona request details: `bigeye/soul/*.yaml`
- generation rules: `bigeye/soul/report_generation_rules.yaml`
- metric contracts and lineage: `bigeye/report_metric_catalog.yaml`

## Bigeye Report Redesign v2

The repo now contains a separate redesign workspace so the current dashboards can remain available while the report package is rebuilt professionally.

V2 redesign assets:
- persona contracts: `bigeye/persona_v2/`
- KPI contracts: `bigeye/kpi_contracts_v2.yaml`
- Superset scaffold: `superset/bigeye_bootstrap_v2/`
- Superset import package: `superset/bigeye_bootstrap_v2_import/`
- validator: `tools/bigeye_v2_validate.py`

Review the redesign scaffold:

```bash
just bigeye-v2-review
just bigeye-v2-validate
just bigeye-v2-sql-check
```

Design intent for v2:
- build dashboards as decision products, not collections of available charts
- move away from over-reused shared charts
- add persona-specific KPI contracts before layout work
- keep legacy dashboards intact until v2 semantic views and assets are approved

Current v2 status:
- contracts and dashboard blueprints are defined
- all five persona semantic SQL view families are now defined in `src/jobs/bigeye_share_ingest.py`
- scorecard and narrative views exist for all five personas
- the v2 Superset import package is publishable from `superset/bigeye_bootstrap_v2_import/`
- appendix dashboards are currently packaged for `it_director`, `project_manager`, and `engineering_senior`

Phase 1 v2 report preview:

```bash
# rebuild reporting views from local Bigeye tables
just bigeye-dashboard-refresh-local

# inspect the new v2 semantic outputs
just bigeye-v2-report-pack
```

Publish the v2 dashboards to Superset side-by-side with legacy:

```bash
just bigeye-v2-superset-publish
```

Phase 1 v2 personas implemented in SQL:
- `it_director`
- `project_manager`
- `engineering_senior`

Phase 2 v2 personas implemented in SQL:
- `system_admin`
- `system_engineer`

Current importable v2 Superset scope:
- `it_director`
- `project_manager`
- `engineering_senior`
- `system_admin`
- `system_engineer`
- appendix dashboards for:
  - `it_director`
  - `project_manager`
  - `engineering_senior`
- published from `superset/bigeye_bootstrap_v2_import/`

Planned execution order:
1. approve persona v2 contracts
2. run design review with stakeholders on the published v2 dashboards
3. add native filters, drill-through behavior, and appendix depth for `system_admin` and `system_engineer`
4. add automated verification for published v2 assets
5. retire legacy persona dashboards only after approval

Engineering report focus:
- metric run reliability trend (14 days)
- top datasets by failure rate (30 days)
- open issue pressure by status
- delta check failure hotspots
- monitoring estate reliability (pass/fail rates, p95 scan volume)
- metric staleness backlog
- open issue aging profile

Management report focus:
- monitoring coverage across the monitored estate (latest month)
- coverage progress trend (12 months)
- billable dataset ranking (latest month)
- monitoring health score
- monitoring footprint by source/schema

Governance report focus:
- metric ownership and mute posture by owner
- collection-to-metric coverage

Data Ops report focus:
- data freshness by Bigeye object
- 30-day monitoring volume and workload
- Bigeye pipeline audit trend

Value and stability package:
- `analytics.bigeye_value_*` tracks realized monitoring value, current constraints, and billable asset attention
- `analytics.bigeye_stability_*` tracks daily control, pipeline recovery, and monitor debt over time
- these assets publish separately from the persona dashboards so they can evolve on their own cadence

Rebuild and review locally:

```bash
just bigeye-value-stability-refresh-local
```

Run the checks individually:

```bash
just bigeye-value-stability-sql-check
just bigeye-value-stability-report
just bigeye-value-stability-superset-publish
```

Published Superset package:
- `Bigeye Value | ROI Realization and Asset Protection`
- `Bigeye Stability | Process Control and Recovery`

Current modeling assumptions:
- `estimated_manual_review_hours_saved = cnt_metric_runs * 0.03`
- `estimated_response_hours_saved = issues_acked_within_sla * 0.50 + issues_closed_within_sla * 1.50`
- `estimated_value_usd = total_saved_hours * 95`
- these are explicit proxy assumptions for internal ROI trending, not finance-grade accounting

Security notes:
- `bigeye/.env` is gitignored; keep credentials only there.
- Rotate credentials immediately if they were ever shared in plaintext channels.

## Persona Revision Tool and AWS Packaging

The Bigeye persona contracts under `bigeye/soul/*.yaml` can now be operated as a revisionable tool instead of only static files in git.

Core components:
- shared model and revision helpers: `src/persona_tool_lib.py`
- local CLI: `tools/persona_revision_cli.py`
- HTTP API: `src/persona_tool_api.py`
- seed utility for S3-backed runtime storage: `tools/persona_seed_store.py`
- container image: `persona_tool/Dockerfile`
- AWS Terraform package: `infra/terraform/aws/persona-tool/`

### Local operator workflow

Install persona tool dependencies:

```bash
just persona-install
```

Use `persona-install` when you want to run the local API or build the container locally. The CLI commands below can run without it if your current Python already has `PyYAML` available.

List personas:

```bash
just persona-list
```

Show one persona:

```bash
just persona-show it_director
```

Show revision history:

```bash
just persona-history it_director
```

Show pending approvals:

```bash
just persona-pending
```

Show approved revisions that still need promotion back to git or another governed target:

```bash
just persona-promotable
```

Run the full workflow in an isolated demo workspace:

```bash
just persona-demo
```

Create a revision with one mutation:

```bash
just persona-revise it_director data-platform "Refine executive request wording" 'analytic_requests[0].request="Show trusted coverage on billable datasets and top risk drivers."'
```

Approval workflow:

1. Submit a revision. This creates a revision snapshot only; it does not update the live persona yet.
2. Review pending revisions.
3. Approve or reject.
4. Mark approved revisions as promoted after they have been exported to git, a PR, or another release control.

`just persona-demo` runs this same sequence in a temporary copy of the persona files, prints each transition, and leaves the temp directory on disk so you can inspect the generated revision files without changing the repo.

Approve a pending revision:

```bash
just persona-approve it_director <revision_id> reviewer_name
```

Reject a pending revision:

```bash
just persona-reject it_director <revision_id> reviewer_name
```

Mark an approved revision as promoted:

```bash
just persona-promote it_director <revision_id> release_manager
```

For multi-field edits, call the CLI directly with repeated `--set` arguments:

```bash
.venv/bin/python tools/persona_revision_cli.py revise \
  --persona-id it_director \
  --author data-platform \
  --summary "Expand IT Director monitoring scope" \
  --set 'review_cadence="daily_and_weekly_summary"' \
  --set 'canonical_metrics[0].visual="kpi_heatmap"'
```

Run the API locally:

```bash
just persona-api-local
```

Default local API URL:
- `http://localhost:8081`
- OpenAPI docs: `http://localhost:8081/docs`

Optional API protection:
- set `PERSONA_TOOL_API_TOKEN`
- send `Authorization: Bearer <token>`

Approval API endpoints:
- `GET /revisions/pending`
- `GET /revisions/promotable`
- `POST /personas/{persona_id}/revisions`
- `POST /personas/{persona_id}/revisions/{revision_id}/approve`
- `POST /personas/{persona_id}/revisions/{revision_id}/reject`
- `POST /personas/{persona_id}/revisions/{revision_id}/promote`

### AWS deployment model

The Terraform package deploys the persona tool to AWS Fargate behind an ALB and stores live persona state plus revision snapshots in S3.

Why this model works:
- git remains the authored baseline
- the running tool can accept safe edits without shelling into containers
- S3 versioning and app-level revision files preserve change history
- approval separates proposed edits from live persona changes
- promoted revisions can be synced back into git with traceable references

Deployment files:
- Terraform: `infra/terraform/aws/persona-tool/`
- image build: `persona_tool/Dockerfile`

High-level deployment flow:

1. Build and push the image to ECR.
2. Seed the initial persona contracts into the target S3 prefix.
3. Apply Terraform in `infra/terraform/aws/persona-tool`.
4. Call the ALB endpoint to list personas and submit revisions.

Example seed flow for S3-backed runtime storage:

```bash
export PERSONA_STORAGE_BACKEND=s3
export PERSONA_S3_BUCKET=<bucket>
export PERSONA_S3_PREFIX=bigeye-personas
.venv/bin/python tools/persona_seed_store.py
```

The Terraform package expects:
- an existing VPC
- public subnets for the ALB
- private subnets for ECS tasks
- an image URI for the persona tool container
- optional Secrets Manager secret for `PERSONA_TOOL_API_TOKEN`

## Defined Data Asset Layers

- `Source`: inbound feeds, APIs, files, CDC streams
- `Connectors`: ingestion adapters and auth clients
- `Warehouse`: structured serving layer
- `Curation`: business logic and semantic transformations
- `Sanitization`: cleansing, null handling, standardization
- `Obfuscation`: tokenization, masking, or hashing for sensitive fields
- `Security`: access controls, row/column filtering, policy checks
- `Pipeline`: orchestrated workflows and dependencies
- `SQL Warehouse`: query-serving and BI acceleration layer
- `API Layer`: data products exposed via service endpoints
- `BI Dashboard`: reporting and analytics consumption
