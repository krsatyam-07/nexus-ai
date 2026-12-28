# Wraps the official terraform-aws-modules SQS module
module "nexusai-module-sqs-ingestionjobs" {
  source  = "terraform-aws-modules/sqs/aws"
  version = "~> 4.2"

  name = "NexusAI-${var.environment}-sqs-IngestionJobs"

  visibility_timeout_seconds = 300
  message_retention_seconds  = 86400

  tags = { Name = "NexusAI-${var.environment}-sqs-IngestionJobs", Application = "NexusAI" }
}
