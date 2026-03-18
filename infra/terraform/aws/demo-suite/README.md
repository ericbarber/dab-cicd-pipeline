# AWS Demo Suite

This Terraform package deploys both hosted demo surfaces from one entrypoint:

- Bigeye persona dashboards in Superset
- Persona revision API tool

It composes the existing modules under:

- [infra/terraform/aws/bigeye-demo](/home/eab480/codex/dab-cicd-pipeline/infra/terraform/aws/bigeye-demo)
- [infra/terraform/aws/persona-tool](/home/eab480/codex/dab-cicd-pipeline/infra/terraform/aws/persona-tool)

## What it provisions

- hosted Superset dashboard service on ECS Fargate
- hosted persona revision API on ECS Fargate
- RDS PostgreSQL for Superset metadata and analytics tables
- one-shot runner task definition for Bigeye ingest/bootstrap
- S3 persona runtime store
- ECR repositories for all images
- optional Route53 aliases for stable team-facing URLs

## Images

You need three images:

```bash
docker build -f superset/demo/Dockerfile -t dab-demo-suite-dashboard:latest .
docker build -f bigeye/demo_runner/Dockerfile -t dab-demo-suite-runner:latest .
docker build -f persona_tool/Dockerfile -t dab-demo-suite-persona:latest .
```

## Apply order

1. Initialize and create the ECR repositories:

```bash
cd infra/terraform/aws/demo-suite
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform apply \
  -target=module.dashboard.aws_ecr_repository.superset \
  -target=module.dashboard.aws_ecr_repository.runner \
  -target=module.persona_tool.aws_ecr_repository.persona
```

2. Push the three images to those repositories.

3. Apply the full stack:

```bash
terraform apply
```

4. Seed the persona S3 store:

```bash
export PERSONA_STORAGE_BACKEND=s3
export PERSONA_S3_BUCKET=$(terraform output -raw persona_bucket_name)
export PERSONA_S3_PREFIX=bigeye-personas
.venv/bin/python tools/persona_seed_store.py
```

5. Initialize dashboard schemas and ingest Bigeye data with the runner task using the outputs:

- `dashboard_runner_task_definition_arn`
- `dashboard_service_security_group_id`

Use the same `aws ecs run-task` patterns documented in [infra/terraform/aws/bigeye-demo/README.md](/home/eab480/codex/dab-cicd-pipeline/infra/terraform/aws/bigeye-demo/README.md).

## Demo endpoints

Without Route53:
- `dashboard_alb_dns_name`
- `persona_alb_dns_name`

With Route53 configured:
- `dashboard_record_fqdn`
- `persona_record_fqdn`

## Recommended demo flow

1. Open the dashboard URL and walk the five persona dashboards.
2. Open the persona tool URL and show revision, approval, and promotion workflow.
3. Re-run the runner task to show data refresh into the hosted dashboard.
