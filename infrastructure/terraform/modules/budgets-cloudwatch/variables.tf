variable "environment" {
  type = string
}

variable "alert_email" {
  description = "Email for budget and alarm notifications"
  type        = string
}

variable "budget_limit_usd" {
  type    = number
  default = 20
}

variable "ec2_instance_id" {
  description = "EC2 instance to alarm on (empty string disables alarm dimensions)"
  type        = string
  default     = ""
}
