variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "environment" {
  type    = string
  default = "prod"
}

variable "account_id" {
  type = string
}

variable "s3_bucket" {
  type = string
}

variable "ami_id" {
  type = string
}

variable "instance_type" {
  type    = string
  default = "t3.large"
}

variable "key_name" {
  type = string
}

variable "admin_cidr" {
  type = string
}

variable "github_repo" {
  type = string
}

variable "alert_email" {
  type = string
}

variable "budget_limit_usd" {
  type    = number
  default = 50
}

variable "cognito_callback_urls" {
  type    = list(string)
  default = []
}

variable "cognito_logout_urls" {
  type    = list(string)
  default = []
}
