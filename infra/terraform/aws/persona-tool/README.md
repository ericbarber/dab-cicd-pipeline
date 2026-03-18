# Persona Tool on AWS

This Terraform package deploys the persona revision API to AWS with:

- ECR repository for the container image
- ECS Fargate service
- Application Load Balancer
- CloudWatch log group
- S3-backed persona contract and revision store
- IAM wiring for S3 access
- Optional Secrets Manager-backed API bearer token

## Deployment model

The service is intentionally narrow:

- persona source of truth stays in `bigeye/soul/*.yaml`
- revisions are created through the API or CLI
- deployed runtime writes live persona state and immutable revision snapshots into S3
- S3 versioning provides another recovery layer beyond the app-level revision history

This keeps persona editing operational without forcing direct git commits for every change while still making changes reviewable and recoverable.

## Prerequisites

1. Existing VPC and subnets
2. Docker image built from [persona_tool/Dockerfile](/home/eab480/codex/dab-cicd-pipeline/persona_tool/Dockerfile)
3. AWS credentials configured for Terraform
4. Optional Secrets Manager secret for `PERSONA_TOOL_API_TOKEN`

## Deploy

1. Build and push the image:

```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com
docker build -f persona_tool/Dockerfile -t dab-persona-tool:latest .
docker tag dab-persona-tool:latest <account>.dkr.ecr.us-east-1.amazonaws.com/dab-persona-tool:latest
docker push <account>.dkr.ecr.us-east-1.amazonaws.com/dab-persona-tool:latest
```

2. Seed S3 with the starting persona contracts:

```bash
export PERSONA_STORAGE_BACKEND=s3
export PERSONA_S3_BUCKET=<bucket>
export PERSONA_S3_PREFIX=bigeye-personas
.venv/bin/python tools/persona_seed_store.py
```

3. Apply Terraform:

```bash
cd infra/terraform/aws/persona-tool
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform apply
```

4. Verify:

```bash
curl http://<alb-dns-name>/health
```

## Operating model

- Git remains the design baseline for persona YAML.
- S3 is the runtime system of record for edits and revisions.
- The API is the editing plane.
- If you want approval and promotion, keep a periodic export job that syncs runtime revisions back into git through pull requests.

## Recommended next layer

If you want stronger governance, add:

1. Cognito or your IdP in front of the ALB instead of static bearer token auth.
2. DynamoDB metadata table for revision approvals and promotion status.
3. CI job that exports approved runtime personas back into the repo and opens a PR.
