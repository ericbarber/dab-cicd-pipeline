output "dashboard_alb_dns_name" {
  description = "Public ALB hostname for the Superset dashboard service."
  value       = module.dashboard.alb_dns_name
}

output "dashboard_record_fqdn" {
  description = "Friendly DNS name for the dashboard when Route53 is configured."
  value       = local.create_dashboard_record ? aws_route53_record.dashboard[0].fqdn : ""
}

output "dashboard_runner_task_definition_arn" {
  description = "Runner task definition ARN for analytics init and Bigeye ingest."
  value       = module.dashboard.runner_task_definition_arn
}

output "dashboard_ecs_cluster_name" {
  description = "ECS cluster name for the hosted dashboard stack."
  value       = module.dashboard.ecs_cluster_name
}

output "dashboard_service_security_group_id" {
  description = "Security group ID to reuse when running the dashboard runner task."
  value       = module.dashboard.service_security_group_id
}

output "persona_alb_dns_name" {
  description = "Public ALB hostname for the persona tool."
  value       = module.persona_tool.alb_dns_name
}

output "persona_ecs_cluster_name" {
  description = "ECS cluster name for the persona tool."
  value       = module.persona_tool.ecs_cluster_name
}

output "persona_record_fqdn" {
  description = "Friendly DNS name for the persona tool when Route53 is configured."
  value       = local.create_persona_record ? aws_route53_record.persona[0].fqdn : ""
}

output "persona_bucket_name" {
  description = "S3 bucket used for persona runtime state and revisions."
  value       = module.persona_tool.persona_bucket_name
}

output "dashboard_ecr_repository_url" {
  description = "ECR repository URL for the Superset dashboard image."
  value       = module.dashboard.superset_ecr_repository_url
}

output "dashboard_runner_ecr_repository_url" {
  description = "ECR repository URL for the Bigeye runner image."
  value       = module.dashboard.runner_ecr_repository_url
}

output "persona_ecr_repository_url" {
  description = "ECR repository URL for the persona tool image."
  value       = module.persona_tool.ecr_repository_url
}
