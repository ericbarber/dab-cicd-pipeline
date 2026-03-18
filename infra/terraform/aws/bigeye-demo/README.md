# Bigeye Persona Dashboard Demo on AWS

This Terraform package deploys the reduced Bigeye persona dashboard demo to AWS with:

- ECR repository for the Superset image
- ECR repository for the Bigeye runner image
- ECS Fargate service for Superset
- ECS Fargate task definition for one-shot analytics init and Bigeye ingest
- Application Load Balancer
- CloudWatch log groups
- RDS PostgreSQL for Superset metadata and analytics tables

This package is for the hosted dashboard demo. The persona revision API already has its own module in [infra/terraform/aws/persona-tool](/home/eab480/codex/dab-cicd-pipeline/infra/terraform/aws/persona-tool).

## Images

Create the ECR repositories first:

```bash
cd infra/terraform/aws/bigeye-demo
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform apply \
  -target=aws_ecr_repository.superset \
  -target=aws_ecr_repository.runner
```

Then build and push the two images.

Superset web image:

```bash
docker build -f superset/demo/Dockerfile -t dab-bigeye-demo-superset:latest .
```

Bigeye runner image:

```bash
docker build -f bigeye/demo_runner/Dockerfile -t dab-bigeye-demo-runner:latest .
```

Push both images to the ECR repositories created by this Terraform package or to your own repositories and set `superset_image_uri` and `runner_image_uri` accordingly.

## Secrets

Create Secrets Manager secrets for:

- the Postgres password
- the Superset admin password
- the Superset secret key
- the Snowflake username
- the Snowflake password

Store each as a plain string or a JSON document with a `password` key for the Postgres secret.

## Deploy

```bash
terraform apply
```

After apply, note these outputs:

- `alb_dns_name`
- `ecs_cluster_name`
- `runner_task_definition_arn`
- `service_security_group_id`

## Bootstrap the database

Initialize the analytics schemas with the runner task:

```bash
aws ecs run-task \
  --cluster <ecs_cluster_name> \
  --launch-type FARGATE \
  --task-definition <runner_task_definition_arn> \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-private-a,subnet-private-b],securityGroups=[<service_security_group_id>],assignPublicIp=DISABLED}" \
  --overrides '{"containerOverrides":[{"name":"runner","command":["bash","-lc","export PGPASSWORD=$POSTGRES_PASSWORD && psql -h $POSTGRES_HOST -p $POSTGRES_PORT -U $POSTGRES_USER -d $POSTGRES_DB -f /app/tools/analytics_init.sql"]}]}'
```

## Ingest Bigeye share data

Run the runner task again with the ingest command:

```bash
aws ecs run-task \
  --cluster <ecs_cluster_name> \
  --launch-type FARGATE \
  --task-definition <runner_task_definition_arn> \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-private-a,subnet-private-b],securityGroups=[<service_security_group_id>],assignPublicIp=DISABLED}" \
  --overrides '{"containerOverrides":[{"name":"runner","command":["python","/app/src/jobs/bigeye_share_ingest.py"]}]}'
```

## Demo URL

Open:

```text
http://<alb_dns_name>
```

Superset bootstraps the reduced five-dashboard persona package on startup:

- `Bigeye V2 | IT Director | Trusted Coverage and Enterprise Risk`
- `Bigeye V2 | Project Manager | Delivery Risk and Backlog Control`
- `Bigeye V2 | System Admin | Pipeline Health and Exception Control`
- `Bigeye V2 | Engineering Senior | Monitor Quality and Technical Debt`
- `Bigeye V2 | System Engineer | Configuration Quality and Opportunity Gaps`

## Operating model

1. Re-run the runner task with `analytics_init.sql` only when you need a clean schema.
2. Re-run the ingest task after refreshing Bigeye share data.
3. Deploy a new Superset image when the dashboard YAML changes.
4. Keep Snowflake credentials in Secrets Manager, not in Terraform variables.
