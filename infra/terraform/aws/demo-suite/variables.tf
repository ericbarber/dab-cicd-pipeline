variable "aws_region" {
  description = "AWS region for deployment."
  type        = string
}

variable "name_prefix" {
  description = "Base prefix used for the demo suite resources."
  type        = string
  default     = "dab-demo-suite"
}

variable "tags" {
  description = "Tags applied to created resources."
  type        = map(string)
  default     = {}
}

variable "vpc_id" {
  description = "Existing VPC where the demo suite will run."
  type        = string
}

variable "public_subnet_ids" {
  description = "Public subnet IDs for ALBs."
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

variable "dashboard_image_uri" {
  description = "Container image URI for the Superset demo service."
  type        = string
  default     = ""
}

variable "dashboard_runner_image_uri" {
  description = "Container image URI for the Bigeye runner task."
  type        = string
  default     = ""
}

variable "persona_tool_image_uri" {
  description = "Container image URI for the persona tool service."
  type        = string
  default     = ""
}

variable "db_password_secret_arn" {
  description = "Secrets Manager ARN containing the Postgres password."
  type        = string
}

variable "superset_admin_password_secret_arn" {
  description = "Secrets Manager ARN containing the Superset admin password."
  type        = string
}

variable "superset_secret_key_secret_arn" {
  description = "Secrets Manager ARN containing SUPERSET_SECRET_KEY."
  type        = string
}

variable "persona_api_token_secret_arn" {
  description = "Optional Secrets Manager ARN containing the persona tool bearer token."
  type        = string
  default     = ""
}

variable "snowflake_host" {
  description = "Snowflake host URL for the Bigeye share."
  type        = string
  default     = ""
}

variable "snowflake_account" {
  description = "Snowflake account identifier when not using snowflake_host."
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
  description = "Secrets Manager ARN containing the Snowflake username."
  type        = string
  default     = ""
}

variable "snowflake_password_secret_arn" {
  description = "Secrets Manager ARN containing the Snowflake password."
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

variable "dashboard_desired_count" {
  description = "Desired ECS task count for Superset."
  type        = number
  default     = 1
}

variable "persona_desired_count" {
  description = "Desired ECS task count for the persona tool."
  type        = number
  default     = 1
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

variable "persona_bucket_name" {
  description = "Existing S3 bucket name for persona storage when create_persona_bucket is false."
  type        = string
  default     = ""
}

variable "create_persona_bucket" {
  description = "Create an S3 bucket for persona storage."
  type        = bool
  default     = true
}

variable "persona_s3_prefix" {
  description = "S3 key prefix for persona files and revisions."
  type        = string
  default     = "bigeye-personas"
}

variable "dashboard_health_check_path" {
  description = "ALB health check path for Superset."
  type        = string
  default     = "/health"
}

variable "persona_health_check_path" {
  description = "ALB health check path for the persona tool."
  type        = string
  default     = "/health"
}

variable "hosted_zone_id" {
  description = "Optional Route53 hosted zone ID for friendly DNS records."
  type        = string
  default     = ""
}

variable "dashboard_record_name" {
  description = "Optional Route53 record name for the dashboard ALB."
  type        = string
  default     = ""
}

variable "persona_record_name" {
  description = "Optional Route53 record name for the persona tool ALB."
  type        = string
  default     = ""
}
