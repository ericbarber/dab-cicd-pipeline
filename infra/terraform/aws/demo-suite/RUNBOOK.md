# Demo Suite Runbook

This runbook gives the exact operator flow for publishing the hosted Bigeye dashboard demo and persona tool to AWS.

## Preconditions

- AWS CLI configured for the target account
- Terraform installed
- Docker installed
- `.venv` available if you plan to seed persona state locally
- `infra/terraform/aws/demo-suite/terraform.tfvars` populated

## 1. Initialize Terraform and create ECR repositories

```bash
cd /home/eab480/codex/dab-cicd-pipeline/infra/terraform/aws/demo-suite
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform apply \
  -target=module.dashboard.aws_ecr_repository.superset \
  -target=module.dashboard.aws_ecr_repository.runner \
  -target=module.persona_tool.aws_ecr_repository.persona
```

Capture the repository URLs:

```bash
export AWS_REGION=$(terraform output -raw dashboard_ecr_repository_url | awk -F. '{print $(NF-3)}')
export DASHBOARD_ECR=$(terraform output -raw dashboard_ecr_repository_url)
export RUNNER_ECR=$(terraform output -raw dashboard_runner_ecr_repository_url)
export PERSONA_ECR=$(terraform output -raw persona_ecr_repository_url)
```

## 2. Build and push all three images

Login to ECR:

```bash
aws ecr get-login-password --region "$AWS_REGION" | \
  docker login --username AWS --password-stdin "$(echo "$DASHBOARD_ECR" | cut -d/ -f1)"
```

Build the images from the repo root:

```bash
cd /home/eab480/codex/dab-cicd-pipeline

docker build -f superset/demo/Dockerfile -t dab-demo-suite-dashboard:latest .
docker build -f bigeye/demo_runner/Dockerfile -t dab-demo-suite-runner:latest .
docker build -f persona_tool/Dockerfile -t dab-demo-suite-persona:latest .
```

Tag and push:

```bash
docker tag dab-demo-suite-dashboard:latest "$DASHBOARD_ECR:latest"
docker push "$DASHBOARD_ECR:latest"

docker tag dab-demo-suite-runner:latest "$RUNNER_ECR:latest"
docker push "$RUNNER_ECR:latest"

docker tag dab-demo-suite-persona:latest "$PERSONA_ECR:latest"
docker push "$PERSONA_ECR:latest"
```

## 3. Apply the full suite

Set image URIs in `terraform.tfvars` if you did not already, then run:

```bash
cd /home/eab480/codex/dab-cicd-pipeline/infra/terraform/aws/demo-suite
terraform apply
```

Capture deployment outputs:

```bash
export ECS_CLUSTER_NAME=$(terraform output -raw dashboard_ecs_cluster_name)
export RUNNER_TASK_DEF=$(terraform output -raw dashboard_runner_task_definition_arn)
export RUNNER_SG=$(terraform output -raw dashboard_service_security_group_id)
export PERSONA_BUCKET=$(terraform output -raw persona_bucket_name)
export DASHBOARD_URL=$(terraform output -raw dashboard_alb_dns_name)
export PERSONA_URL=$(terraform output -raw persona_alb_dns_name)
```

If Route53 aliases are configured, prefer:

```bash
terraform output -raw dashboard_record_fqdn
terraform output -raw persona_record_fqdn
```

## 4. Seed persona runtime storage

From the repo root:

```bash
cd /home/eab480/codex/dab-cicd-pipeline
export PERSONA_STORAGE_BACKEND=s3
export PERSONA_S3_BUCKET="$PERSONA_BUCKET"
export PERSONA_S3_PREFIX=bigeye-personas
.venv/bin/python tools/persona_seed_store.py
```

## 5. Prepare runner network values

Use the private subnets from `terraform.tfvars`.
Example:

```bash
export RUNNER_SUBNETS='subnet-private-a,subnet-private-b'
```

## 6. Initialize dashboard schemas

Run the one-shot task:

```bash
aws ecs run-task \
  --region "$AWS_REGION" \
  --cluster "$ECS_CLUSTER_NAME" \
  --launch-type FARGATE \
  --task-definition "$RUNNER_TASK_DEF" \
  --network-configuration "awsvpcConfiguration={subnets=[$RUNNER_SUBNETS],securityGroups=[$RUNNER_SG],assignPublicIp=DISABLED}" \
  --overrides '{"containerOverrides":[{"name":"runner","command":["bash","-lc","export PGPASSWORD=$POSTGRES_PASSWORD && psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -f /app/tools/analytics_init.sql"]}]}'
```

## 7. Ingest the Bigeye Snowflake share

Run the ingest task:

```bash
aws ecs run-task \
  --region "$AWS_REGION" \
  --cluster "$ECS_CLUSTER_NAME" \
  --launch-type FARGATE \
  --task-definition "$RUNNER_TASK_DEF" \
  --network-configuration "awsvpcConfiguration={subnets=[$RUNNER_SUBNETS],securityGroups=[$RUNNER_SG],assignPublicIp=DISABLED}" \
  --overrides '{"containerOverrides":[{"name":"runner","command":["python","/app/src/jobs/bigeye_share_ingest.py"]}]}'
```

## 8. Verify the hosted demo

Dashboard:

```text
http://$DASHBOARD_URL
```

Persona tool:

```text
http://$PERSONA_URL/docs
```

Expected dashboard package:
- `Bigeye V2 | IT Director | Trusted Coverage and Enterprise Risk`
- `Bigeye V2 | Project Manager | Delivery Risk and Backlog Control`
- `Bigeye V2 | System Admin | Pipeline Health and Exception Control`
- `Bigeye V2 | Engineering Senior | Monitor Quality and Technical Debt`
- `Bigeye V2 | System Engineer | Configuration Quality and Opportunity Gaps`

## 9. Refresh flow during a team demo

If you need to show a data refresh:

```bash
aws ecs run-task \
  --region "$AWS_REGION" \
  --cluster "$ECS_CLUSTER_NAME" \
  --launch-type FARGATE \
  --task-definition "$RUNNER_TASK_DEF" \
  --network-configuration "awsvpcConfiguration={subnets=[$RUNNER_SUBNETS],securityGroups=[$RUNNER_SG],assignPublicIp=DISABLED}" \
  --overrides '{"containerOverrides":[{"name":"runner","command":["python","/app/src/jobs/bigeye_share_ingest.py","--reporting-only","--pipeline-name","bigeye_reporting_refresh"]}]}'
```

## 10. Team demo sequence

1. Open the hosted dashboard URL.
2. Walk the five persona dashboards.
3. Open the persona tool URL and show revision lifecycle.
4. Trigger a runner refresh task.
5. Return to the dashboard and reload.
