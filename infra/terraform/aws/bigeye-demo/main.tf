data "aws_caller_identity" "current" {}

locals {
  merged_tags = merge(
    {
      Project   = var.name_prefix
      ManagedBy = "terraform"
    },
    var.tags,
  )

  db_subnet_ids      = length(var.db_subnet_ids) > 0 ? var.db_subnet_ids : var.private_subnet_ids
  superset_image_uri = var.superset_image_uri != "" ? var.superset_image_uri : "${aws_ecr_repository.superset.repository_url}:latest"
  runner_image_uri   = var.runner_image_uri != "" ? var.runner_image_uri : "${aws_ecr_repository.runner.repository_url}:latest"
  rds_endpoint       = aws_db_instance.demo.address
  db_password_value  = try(jsondecode(data.aws_secretsmanager_secret_version.db_password.secret_string)["password"], data.aws_secretsmanager_secret_version.db_password.secret_string)
  secret_arns = compact([
    var.db_password_secret_arn,
    var.superset_admin_password_secret_arn,
    var.superset_secret_key_secret_arn,
    var.snowflake_user_secret_arn,
    var.snowflake_password_secret_arn,
  ])
  runner_env = [
    { name = "POSTGRES_HOST", value = local.rds_endpoint },
    { name = "POSTGRES_PORT", value = "5432" },
    { name = "POSTGRES_DB", value = var.db_name },
    { name = "POSTGRES_USER", value = var.db_username },
    { name = "PGHOST", value = local.rds_endpoint },
    { name = "PGPORT", value = "5432" },
    { name = "PGDATABASE", value = var.db_name },
    { name = "PGUSER", value = var.db_username },
    { name = "SNOWFLAKE_HOST", value = var.snowflake_host },
    { name = "SNOWFLAKE_ACCOUNT", value = var.snowflake_account },
    { name = "SNOWFLAKE_WAREHOUSE", value = var.snowflake_warehouse },
    { name = "SNOWFLAKE_ROLE", value = var.snowflake_role },
    { name = "BIGEYE_SNOWFLAKE_DATABASE", value = var.bigeye_snowflake_database },
    { name = "BIGEYE_SNOWFLAKE_SCHEMA", value = var.bigeye_snowflake_schema },
  ]
}

resource "aws_ecr_repository" "superset" {
  name                 = "${var.name_prefix}-superset"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = local.merged_tags
}

resource "aws_ecr_repository" "runner" {
  name                 = "${var.name_prefix}-runner"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = local.merged_tags
}

resource "aws_cloudwatch_log_group" "superset" {
  name              = "/ecs/${var.name_prefix}/superset"
  retention_in_days = 30
  tags              = local.merged_tags
}

resource "aws_cloudwatch_log_group" "runner" {
  name              = "/ecs/${var.name_prefix}/runner"
  retention_in_days = 30
  tags              = local.merged_tags
}

resource "aws_ecs_cluster" "demo" {
  name = var.name_prefix
  tags = local.merged_tags
}

resource "aws_iam_role" "execution" {
  name = "${var.name_prefix}-execution"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "ecs-tasks.amazonaws.com"
      }
      Action = "sts:AssumeRole"
    }]
  })

  tags = local.merged_tags
}

resource "aws_iam_role_policy_attachment" "execution_ecs" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy" "execution_secrets" {
  count = length(local.secret_arns) > 0 ? 1 : 0
  name  = "${var.name_prefix}-execution-secrets"
  role  = aws_iam_role.execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["secretsmanager:GetSecretValue"]
      Resource = local.secret_arns
    }]
  })
}

resource "aws_iam_role" "task" {
  name = "${var.name_prefix}-task"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "ecs-tasks.amazonaws.com"
      }
      Action = "sts:AssumeRole"
    }]
  })

  tags = local.merged_tags
}

resource "aws_security_group" "alb" {
  name        = "${var.name_prefix}-alb"
  description = "ALB security group for the Bigeye demo"
  vpc_id      = var.vpc_id

  ingress {
    description = "HTTP"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = local.merged_tags
}

resource "aws_security_group" "service" {
  name        = "${var.name_prefix}-service"
  description = "ECS security group for the Bigeye demo"
  vpc_id      = var.vpc_id

  ingress {
    description     = "Superset traffic from ALB"
    from_port       = var.superset_container_port
    to_port         = var.superset_container_port
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = local.merged_tags
}

resource "aws_security_group" "db" {
  name        = "${var.name_prefix}-db"
  description = "RDS security group for the Bigeye demo"
  vpc_id      = var.vpc_id

  ingress {
    description     = "Postgres from ECS tasks"
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.service.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = local.merged_tags
}

resource "aws_db_subnet_group" "demo" {
  name       = "${var.name_prefix}-db"
  subnet_ids = local.db_subnet_ids
  tags       = local.merged_tags
}

resource "aws_db_instance" "demo" {
  identifier                  = var.name_prefix
  engine                      = "postgres"
  engine_version              = "16.3"
  instance_class              = var.db_instance_class
  allocated_storage           = var.db_allocated_storage
  max_allocated_storage       = var.db_allocated_storage * 2
  db_name                     = var.db_name
  username                    = var.db_username
  manage_master_user_password = false
  password                    = local.db_password_value
  db_subnet_group_name        = aws_db_subnet_group.demo.name
  vpc_security_group_ids      = [aws_security_group.db.id]
  multi_az                    = var.db_multi_az
  skip_final_snapshot         = true
  publicly_accessible         = false
  backup_retention_period     = 7
  storage_encrypted           = true
  deletion_protection         = false
  tags                        = local.merged_tags
}

data "aws_secretsmanager_secret_version" "db_password" {
  secret_id = var.db_password_secret_arn
}

data "aws_secretsmanager_secret_version" "superset_admin_password" {
  secret_id = var.superset_admin_password_secret_arn
}

data "aws_secretsmanager_secret_version" "superset_secret_key" {
  secret_id = var.superset_secret_key_secret_arn
}

resource "aws_lb" "superset" {
  name               = substr(replace(var.name_prefix, "_", "-"), 0, 32)
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = var.public_subnet_ids
  tags               = local.merged_tags
}

resource "aws_lb_target_group" "superset" {
  name        = substr("${replace(var.name_prefix, "_", "-")}-tg", 0, 32)
  port        = var.superset_container_port
  protocol    = "HTTP"
  target_type = "ip"
  vpc_id      = var.vpc_id

  health_check {
    enabled             = true
    healthy_threshold   = 2
    unhealthy_threshold = 2
    interval            = 30
    timeout             = 5
    path                = var.health_check_path
    matcher             = "200"
  }

  tags = local.merged_tags
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.superset.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.superset.arn
  }
}

resource "aws_ecs_task_definition" "superset" {
  family                   = "${var.name_prefix}-superset"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = tostring(var.superset_container_cpu)
  memory                   = tostring(var.superset_container_memory)
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn

  container_definitions = jsonencode([
    {
      name      = "superset"
      image     = local.superset_image_uri
      essential = true
      portMappings = [{
        containerPort = var.superset_container_port
        hostPort      = var.superset_container_port
        protocol      = "tcp"
      }]
      environment = [
        { name = "POSTGRES_HOST", value = local.rds_endpoint },
        { name = "POSTGRES_PORT", value = "5432" },
        { name = "POSTGRES_DB", value = var.db_name },
        { name = "POSTGRES_USER", value = var.db_username },
        { name = "SUPERSET_ADMIN_USER", value = var.superset_admin_user },
        { name = "SUPERSET_ADMIN_EMAIL", value = var.superset_admin_email },
      ]
      secrets = [
        { name = "POSTGRES_PASSWORD", valueFrom = var.db_password_secret_arn },
        { name = "SUPERSET_ADMIN_PASSWORD", valueFrom = var.superset_admin_password_secret_arn },
        { name = "SUPERSET_SECRET_KEY", valueFrom = var.superset_secret_key_secret_arn },
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = aws_cloudwatch_log_group.superset.name
          awslogs-region        = var.aws_region
          awslogs-stream-prefix = "ecs"
        }
      }
    }
  ])

  tags = local.merged_tags
}

resource "aws_ecs_service" "superset" {
  name            = "${var.name_prefix}-superset"
  cluster         = aws_ecs_cluster.demo.id
  task_definition = aws_ecs_task_definition.superset.arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [aws_security_group.service.id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.superset.arn
    container_name   = "superset"
    container_port   = var.superset_container_port
  }

  depends_on = [aws_lb_listener.http]
  tags       = local.merged_tags
}

resource "aws_ecs_task_definition" "runner" {
  family                   = "${var.name_prefix}-runner"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = tostring(var.runner_container_cpu)
  memory                   = tostring(var.runner_container_memory)
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn

  container_definitions = jsonencode([
    {
      name        = "runner"
      image       = local.runner_image_uri
      essential   = true
      environment = local.runner_env
      secrets = concat(
        [{ name = "POSTGRES_PASSWORD", valueFrom = var.db_password_secret_arn }],
        var.snowflake_user_secret_arn != "" ? [{ name = "SNOWFLAKE_USER", valueFrom = var.snowflake_user_secret_arn }] : [],
        var.snowflake_password_secret_arn != "" ? [{ name = "SNOWFLAKE_PASSWORD", valueFrom = var.snowflake_password_secret_arn }] : []
      )
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = aws_cloudwatch_log_group.runner.name
          awslogs-region        = var.aws_region
          awslogs-stream-prefix = "ecs"
        }
      }
    }
  ])

  tags = local.merged_tags
}
