# Wraps the official terraform-aws-modules ECR module (one repo per call)
locals {
  repos = [
    "nexusai-backend-api",
    "nexusai-frontend-web",
    "nexusai-worker-sqs",
    "nexusai-mcp-server"
  ]
}

module "nexusai-module-ecr-repository" {
  source  = "terraform-aws-modules/ecr/aws"
  version = "~> 2.3"

  for_each = toset(local.repos)

  repository_name                 = each.value
  repository_image_tag_mutability = "MUTABLE"
  repository_image_scan_on_push   = true
  repository_force_delete         = true # dev teardown; set false in prod
  repository_lifecycle_policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep the 10 most recently pushed images"
      selection = {
        tagStatus   = "any"
        countType   = "imageCountMoreThan"
        countNumber = 10
      }
      action = { type = "expire" }
    }]
  })

  tags = { Environment = var.environment, Application = "NexusAI" }
}

data "aws_caller_identity" "current" {}
data "aws_region" "current" {}
