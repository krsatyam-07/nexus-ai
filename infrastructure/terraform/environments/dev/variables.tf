variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "dev"
}

variable "account_id" {
  description = "AWS account ID"
  type        = string
}

variable "s3_bucket" {
  description = "S3 bucket name for NexusAI documents/artifacts (must be lowercase, globally unique)"
  type        = string
}

variable "ami_id" {
  description = "Amazon Linux 2023 AMI ID"
  type        = string
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "t3.medium"
}

variable "key_name" {
  description = "EC2 Key Pair name"
  type        = string
}

variable "admin_cidr" {
  description = "CIDR allowed to SSH into EC2 (e.g. 203.0.113.5/32)"
  type        = string
}

variable "github_repo" {
  description = "GitHub repo in owner/repo format for OIDC trust"
  type        = string
}

variable "alert_email" {
  description = "Email for budget and alarm notifications"
  type        = string
}

variable "budget_limit_usd" {
  description = "Monthly AWS Budgets limit in USD"
  type        = number
  default     = 20
}

variable "cognito_callback_urls" {
  description = "Allowed Cognito OAuth callback URLs"
  type        = list(string)
  default     = ["http://localhost:3000/callback"]
}

variable "cognito_logout_urls" {
  description = "Allowed Cognito logout URLs"
  type        = list(string)
  default     = ["http://localhost:3000"]
}
