output "superset_ecr_repository_url" {
  description = "ECR repository URL for the Superset demo image."
  value       = aws_ecr_repository.superset.repository_url
}

output "runner_ecr_repository_url" {
  description = "ECR repository URL for the Bigeye runner image."
  value       = aws_ecr_repository.runner.repository_url
}

output "ecs_cluster_name" {
  description = "ECS cluster name."
  value       = aws_ecs_cluster.demo.name
}

output "superset_service_name" {
  description = "ECS service name for Superset."
  value       = aws_ecs_service.superset.name
}

output "superset_task_definition_arn" {
  description = "Task definition ARN for the Superset web service."
  value       = aws_ecs_task_definition.superset.arn
}

output "runner_task_definition_arn" {
  description = "Task definition ARN for the Bigeye runner task."
  value       = aws_ecs_task_definition.runner.arn
}

output "alb_dns_name" {
  description = "Public ALB hostname for the hosted demo."
  value       = aws_lb.superset.dns_name
}

output "alb_zone_id" {
  description = "Route53 zone ID for the Superset ALB."
  value       = aws_lb.superset.zone_id
}

output "rds_endpoint" {
  description = "RDS endpoint used by Superset and the runner task."
  value       = aws_db_instance.demo.address
}

output "service_security_group_id" {
  description = "Security group ID used by the ECS service and runner task."
  value       = aws_security_group.service.id
}
