# Wraps the official terraform-aws-modules Secrets Manager module
module "nexusai-module-secrets-dbpassword" {
  source  = "terraform-aws-modules/secrets-manager/aws"
  version = "~> 1.3"

  name                    = "NexusAI-${var.environment}-secrets-DBPassword"
  description             = "NexusAI PostgreSQL password"
  recovery_window_in_days = 0 # force-delete for dev teardown
  create_random_password  = true
  random_password_length  = 32
  ignore_secret_changes   = false

  tags = { Name = "NexusAI-${var.environment}-secrets-DBPassword", Application = "NexusAI" }
}
