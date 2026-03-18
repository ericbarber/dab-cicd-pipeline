data "aws_caller_identity" "current" {}

locals {
  merged_tags = merge(
    {
      Project   = var.name_prefix
      ManagedBy = "terraform"
    },
    var.tags,
  )

  resolved_bucket_name = var.create_persona_bucket ? aws_s3_bucket.persona[0].bucket : var.persona_bucket_name
  image_uri            = var.image_uri != "" ? var.image_uri : "${aws_ecr_repository.persona.repository_url}:latest"
  s3_prefix            = trim(var.persona_s3_prefix, "/")
}

resource "aws_cloudwatch_log_group" "persona" {
  name              = "/ecs/${var.name_prefix}"
  retention_in_days = 30
  tags              = local.merged_tags
}

resource "aws_s3_bucket" "persona" {
  count  = var.create_persona_bucket ? 1 : 0
  bucket = var.persona_bucket_name != "" ? var.persona_bucket_name : "${var.name_prefix}-${data.aws_caller_identity.current.account_id}-${var.aws_region}"
  tags   = local.merged_tags
}

resource "aws_s3_bucket_versioning" "persona" {
  count  = var.create_persona_bucket ? 1 : 0
  bucket = aws_s3_bucket.persona[0].id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "persona" {
  count  = var.create_persona_bucket ? 1 : 0
  bucket = aws_s3_bucket.persona[0].bucket

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_ecr_repository" "persona" {
  name                 = var.name_prefix
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = local.merged_tags
}

resource "aws_ecs_cluster" "persona" {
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
  count = var.persona_api_token_secret_arn != "" ? 1 : 0
  name  = "${var.name_prefix}-execution-secrets"
  role  = aws_iam_role.execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["secretsmanager:GetSecretValue"]
      Resource = [var.persona_api_token_secret_arn]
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

resource "aws_iam_role_policy" "task_s3" {
  name = "${var.name_prefix}-task-s3"
  role = aws_iam_role.task.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = ["arn:aws:s3:::${local.resolved_bucket_name}"]
        Condition = {
          StringLike = {
            "s3:prefix" = ["${local.s3_prefix}", "${local.s3_prefix}/*"]
          }
        }
      },
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject"
        ]
        Resource = ["arn:aws:s3:::${local.resolved_bucket_name}/${local.s3_prefix}/*"]
      }
    ]
  })
}

resource "aws_security_group" "alb" {
  name        = "${var.name_prefix}-alb"
  description = "ALB security group for persona tool"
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
  description = "ECS service security group for persona tool"
  vpc_id      = var.vpc_id

  ingress {
    description     = "Traffic from ALB"
    from_port       = var.container_port
    to_port         = var.container_port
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

resource "aws_lb" "persona" {
  name               = substr(replace(var.name_prefix, "_", "-"), 0, 32)
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = var.public_subnet_ids
  tags               = local.merged_tags
}

resource "aws_lb_target_group" "persona" {
  name        = substr("${replace(var.name_prefix, "_", "-")}-tg", 0, 32)
  port        = var.container_port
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
  load_balancer_arn = aws_lb.persona.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.persona.arn
  }
}

resource "aws_ecs_task_definition" "persona" {
  family                   = var.name_prefix
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = tostring(var.container_cpu)
  memory                   = tostring(var.container_memory)
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn

  container_definitions = jsonencode([
    {
      name      = "persona-tool"
      image     = local.image_uri
      essential = true
      portMappings = [
        {
          containerPort = var.container_port
          hostPort      = var.container_port
          protocol      = "tcp"
        }
      ]
      environment = [
        {
          name  = "PERSONA_STORAGE_BACKEND"
          value = "s3"
        },
        {
          name  = "PERSONA_S3_BUCKET"
          value = local.resolved_bucket_name
        },
        {
          name  = "PERSONA_S3_PREFIX"
          value = local.s3_prefix
        }
      ]
      secrets = var.persona_api_token_secret_arn != "" ? [
        {
          name      = "PERSONA_TOOL_API_TOKEN"
          valueFrom = var.persona_api_token_secret_arn
        }
      ] : []
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = aws_cloudwatch_log_group.persona.name
          awslogs-region        = var.aws_region
          awslogs-stream-prefix = "persona-tool"
        }
      }
    }
  ])

  tags = local.merged_tags
}

resource "aws_ecs_service" "persona" {
  name            = var.name_prefix
  cluster         = aws_ecs_cluster.persona.id
  task_definition = aws_ecs_task_definition.persona.arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [aws_security_group.service.id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.persona.arn
    container_name   = "persona-tool"
    container_port   = var.container_port
  }

  depends_on = [aws_lb_listener.http]
  tags       = local.merged_tags
}
