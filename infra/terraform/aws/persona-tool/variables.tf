variable "aws_region" {
  description = "AWS region for deployment."
  type        = string
}

variable "name_prefix" {
  description = "Prefix used for AWS resource names."
  type        = string
  default     = "persona-tool"
}

variable "tags" {
  description = "Tags applied to created resources."
  type        = map(string)
  default     = {}
}

variable "vpc_id" {
  description = "Existing VPC where the service will run."
  type        = string
}

variable "public_subnet_ids" {
  description = "Public subnet IDs for the ALB."
  type        = list(string)
}

variable "private_subnet_ids" {
  description = "Private subnet IDs for the ECS service."
  type        = list(string)
}

variable "container_port" {
  description = "Persona tool container port."
  type        = number
  default     = 8080
}

variable "container_cpu" {
  description = "Fargate CPU units."
  type        = number
  default     = 512
}

variable "container_memory" {
  description = "Fargate memory in MiB."
  type        = number
  default     = 1024
}

variable "desired_count" {
  description = "Desired ECS task count."
  type        = number
  default     = 1
}

variable "image_uri" {
  description = "Container image URI to deploy. If empty, the created ECR repository is output for later use."
  type        = string
  default     = ""
}

variable "create_persona_bucket" {
  description = "Create an S3 bucket for persona storage. If false, provide persona_bucket_name."
  type        = bool
  default     = true
}

variable "persona_bucket_name" {
  description = "Existing S3 bucket name for persona storage when create_persona_bucket is false."
  type        = string
  default     = ""
}

variable "persona_s3_prefix" {
  description = "S3 key prefix for persona files and revisions."
  type        = string
  default     = "persona-tool"
}

variable "persona_api_token_secret_arn" {
  description = "Optional Secrets Manager ARN containing the bearer token for the API."
  type        = string
  default     = ""
}

variable "health_check_path" {
  description = "ALB target group health check path."
  type        = string
  default     = "/health"
}
