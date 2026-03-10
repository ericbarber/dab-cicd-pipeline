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
- Task 2: run a Spark job container and write parquet to `s3a://lakehouse/bronze/sample_etl`

Note: the DAG uses Docker network `dab-cicd-pipeline_default`. If your compose project name differs, update the `network_mode` in the DAG file.

## Development Workflow

1. Build data logic in `src/jobs` and `src/sql`.
2. Run local integration via Airflow + Spark + MinIO or with `python tools/dab_local_adapter.py --target dev-local run`.
3. Add tests in `src/tests` and run in CI.
4. Validate DAB contracts with `python tools/dab_local_adapter.py --target dev-local validate`.
5. Promote the same pipeline structure to Azure when access becomes available.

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
