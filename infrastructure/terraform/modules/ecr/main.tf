locals {
  repos = [
    "NexusAI-ECR-BackendAPI",
    "NexusAI-ECR-Frontend",
    "NexusAI-ECR-Worker",
    "NexusAI-ECR-MCPServer"
  ]
}

resource "aws_ecr_repository" "repos" {
  for_each             = toset(local.repos)
  name                 = each.value
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = { Environment = var.environment }
}

output "registry_url" {
  value = "${data.aws_caller_identity.current.account_id}.dkr.ecr.${data.aws_region.current.name}.amazonaws.com"
}

output "repo_names" {
  value = local.repos
}

data "aws_caller_identity" "current" {}
data "aws_region" "current" {}
