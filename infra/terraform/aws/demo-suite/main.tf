locals {
  merged_tags = merge(
    {
      Project   = var.name_prefix
      ManagedBy = "terraform"
    },
    var.tags,
  )

  create_dashboard_record = var.hosted_zone_id != "" && var.dashboard_record_name != ""
  create_persona_record   = var.hosted_zone_id != "" && var.persona_record_name != ""
}

module "dashboard" {
  source = "../bigeye-demo"

  aws_region                         = var.aws_region
  name_prefix                        = "${var.name_prefix}-dashboard"
  tags                               = local.merged_tags
  vpc_id                             = var.vpc_id
  public_subnet_ids                  = var.public_subnet_ids
  private_subnet_ids                 = var.private_subnet_ids
  db_subnet_ids                      = var.db_subnet_ids
  desired_count                      = var.dashboard_desired_count
  superset_image_uri                 = var.dashboard_image_uri
  runner_image_uri                   = var.dashboard_runner_image_uri
  db_password_secret_arn             = var.db_password_secret_arn
  superset_admin_user                = var.superset_admin_user
  superset_admin_email               = var.superset_admin_email
  superset_admin_password_secret_arn = var.superset_admin_password_secret_arn
  superset_secret_key_secret_arn     = var.superset_secret_key_secret_arn
  snowflake_host                     = var.snowflake_host
  snowflake_account                  = var.snowflake_account
  snowflake_warehouse                = var.snowflake_warehouse
  snowflake_role                     = var.snowflake_role
  snowflake_user_secret_arn          = var.snowflake_user_secret_arn
  snowflake_password_secret_arn      = var.snowflake_password_secret_arn
  bigeye_snowflake_database          = var.bigeye_snowflake_database
  bigeye_snowflake_schema            = var.bigeye_snowflake_schema
  health_check_path                  = var.dashboard_health_check_path
}

module "persona_tool" {
  source = "../persona-tool"

  aws_region                   = var.aws_region
  name_prefix                  = "${var.name_prefix}-persona"
  tags                         = local.merged_tags
  vpc_id                       = var.vpc_id
  public_subnet_ids            = var.public_subnet_ids
  private_subnet_ids           = var.private_subnet_ids
  desired_count                = var.persona_desired_count
  image_uri                    = var.persona_tool_image_uri
  create_persona_bucket        = var.create_persona_bucket
  persona_bucket_name          = var.persona_bucket_name
  persona_s3_prefix            = var.persona_s3_prefix
  persona_api_token_secret_arn = var.persona_api_token_secret_arn
  health_check_path            = var.persona_health_check_path
}

resource "aws_route53_record" "dashboard" {
  count   = local.create_dashboard_record ? 1 : 0
  zone_id = var.hosted_zone_id
  name    = var.dashboard_record_name
  type    = "A"

  alias {
    name                   = module.dashboard.alb_dns_name
    zone_id                = module.dashboard.alb_zone_id
    evaluate_target_health = true
  }
}

resource "aws_route53_record" "persona" {
  count   = local.create_persona_record ? 1 : 0
  zone_id = var.hosted_zone_id
  name    = var.persona_record_name
  type    = "A"

  alias {
    name                   = module.persona_tool.alb_dns_name
    zone_id                = module.persona_tool.alb_zone_id
    evaluate_target_health = true
  }
}
