# Wraps the official terraform-aws-modules Step Functions module
# It creates the execution role + scoped SQS permissions automatically
# via service_integrations — no hand-written IAM needed.
module "nexusai-module-sfn-ingestion" {
  source  = "terraform-aws-modules/step-functions/aws"
  version = "~> 4.2"

  name = "NexusAI-${var.environment}-sfn-DocumentIngestion"
  type = "STANDARD"

  definition = jsonencode({
    Comment = "Document ingestion: validate -> notify ingestion queue -> complete"
    StartAt = "ValidateDocument"
    States = {
      ValidateDocument = {
        Type   = "Pass"
        Result = "valid"
        Next   = "NotifyIngestionQueue"
      }
      NotifyIngestionQueue = {
        Type     = "Task"
        Resource = "arn:aws:states:::sqs:sendMessage"
        Parameters = {
          "QueueUrl"      = var.sqs_queue_url
          "MessageBody.$" = "$"
        }
        Next = "Complete"
      }
      Complete = { Type = "Succeed" }
    }
  })

  # Grants the state machine permission to call sqs:SendMessage on our queue
  service_integrations = {
    sqs = {
      sqs = [var.sqs_queue_arn]
    }
  }

  tags = { Name = "NexusAI-${var.environment}-sfn-DocumentIngestion", Application = "NexusAI" }
}
