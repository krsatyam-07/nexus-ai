variable "environment" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "account_id" {
  type = string
}

variable "s3_bucket" {
  type = string
}

variable "github_repo" {
  type    = string
  default = "<your-username>/nexus-ai"
}

variable "sqs_queue_arn" {
  description = "ARN of the jobs SQS queue the EC2 role may access"
  type        = string
}
