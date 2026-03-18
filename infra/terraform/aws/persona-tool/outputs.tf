output "persona_bucket_name" {
  description = "S3 bucket storing persona contracts and revisions."
  value       = local.resolved_bucket_name
}

output "ecr_repository_url" {
  description = "ECR repository URL for the persona tool image."
  value       = aws_ecr_repository.persona.repository_url
}

output "ecs_cluster_name" {
  description = "ECS cluster name."
  value       = aws_ecs_cluster.persona.name
}

output "ecs_service_name" {
  description = "ECS service name."
  value       = aws_ecs_service.persona.name
}

output "alb_dns_name" {
  description = "Public ALB hostname for the persona tool."
  value       = aws_lb.persona.dns_name
}

output "alb_zone_id" {
  description = "Route53 zone ID for the persona tool ALB."
  value       = aws_lb.persona.zone_id
}
