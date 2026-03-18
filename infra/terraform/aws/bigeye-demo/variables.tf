variable "aws_region" {
  description = "AWS region for deployment."
  type        = string
}

variable "name_prefix" {
  description = "Prefix used for AWS resource names."
  type        = string
  default     = "dab-bigeye-demo"
}

variable "tags" {
  description = "Tags applied to created resources."
  type        = map(string)
  default     = {}
}

variable "vpc_id" {
  description = "Existing VPC where the demo stack will run."
  type        = string
}

variable "public_subnet_ids" {
  description = "Public subnet IDs for the ALB."
  type        = list(string)
}

variable "private_subnet_ids" {
  description = "Private subnet IDs for ECS services and tasks."
  type        = list(string)
}

variable "db_subnet_ids" {
  description = "Subnet IDs for the RDS instance. Defaults to private_subnet_ids when empty."
  type        = list(string)
  default     = []
}

variable "superset_container_port" {
  description = "Superset container port."
  type        = number
  default     = 8088
}

variable "superset_container_cpu" {
  description = "Fargate CPU units for the Superset service."
  type        = number
  default     = 1024
}

variable "superset_container_memory" {
  description = "Fargate memory in MiB for the Superset service."
  type        = number
  default     = 2048
}

variable "runner_container_cpu" {
  description = "Fargate CPU units for the one-shot runner task."
  type        = number
  default     = 1024
}

variable "runner_container_memory" {
  description = "Fargate memory in MiB for the one-shot runner task."
  type        = number
  default     = 2048
}

variable "desired_count" {
  description = "Desired ECS task count for Superset."
  type        = number
  default     = 1
}

variable "superset_image_uri" {
  description = "Container image URI for the Superset demo service. If empty, the created ECR repository URL is output for later use."
  type        = string
  default     = ""
}

variable "runner_image_uri" {
  description = "Container image URI for the Bigeye runner task. If empty, the created ECR repository URL is output for later use."
  type        = string
  default     = ""
}

variable "db_name" {
  description = "Database name for Superset metadata and analytics data."
  type        = string
  default     = "pipeline"
}

variable "db_username" {
  description = "Database username."
  type        = string
  default     = "pipeline"
}

variable "db_password_secret_arn" {
  description = "Secrets Manager ARN containing the Postgres password as a plain string."
  type        = string
}

variable "db_instance_class" {
  description = "RDS instance class."
  type        = string
  default     = "db.t4g.small"
}

variable "db_allocated_storage" {
  description = "Allocated storage for the RDS instance in GiB."
  type        = number
  default     = 20
}

variable "db_multi_az" {
  description = "Whether to enable Multi-AZ for RDS."
  type        = bool
  default     = false
}

variable "superset_admin_user" {
  description = "Superset admin username."
  type        = string
  default     = "admin"
}

variable "superset_admin_email" {
  description = "Superset admin email."
  type        = string
  default     = "admin@example.com"
}

variable "superset_admin_password_secret_arn" {
  description = "Secrets Manager ARN containing the Superset admin password as a plain string."
  type        = string
}

variable "superset_secret_key_secret_arn" {
  description = "Secrets Manager ARN containing SUPERSET_SECRET_KEY as a plain string."
  type        = string
}

variable "snowflake_host" {
  description = "Snowflake host URL for the Bigeye share."
  type        = string
  default     = ""
}

variable "snowflake_account" {
  description = "Snowflake account identifier. Use when not passing snowflake_host."
  type        = string
  default     = ""
}

variable "snowflake_warehouse" {
  description = "Snowflake warehouse used for the share."
  type        = string
  default     = ""
}

variable "snowflake_role" {
  description = "Optional Snowflake role."
  type        = string
  default     = ""
}

variable "snowflake_user_secret_arn" {
  description = "Secrets Manager ARN containing the Snowflake username as a plain string."
  type        = string
  default     = ""
}

variable "snowflake_password_secret_arn" {
  description = "Secrets Manager ARN containing the Snowflake password as a plain string."
  type        = string
  default     = ""
}

variable "bigeye_snowflake_database" {
  description = "Source Snowflake database for the Bigeye share."
  type        = string
  default     = ""
}

variable "bigeye_snowflake_schema" {
  description = "Source Snowflake schema for the Bigeye share."
  type        = string
  default     = ""
}

variable "health_check_path" {
  description = "ALB target group health check path."
  type        = string
  default     = "/health"
}
