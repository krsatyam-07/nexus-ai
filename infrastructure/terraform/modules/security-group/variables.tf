variable "environment" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "admin_cidr" {
  description = "CIDR allowed to SSH (e.g. 203.0.113.5/32)"
  type        = string
  default     = "0.0.0.0/0" # tighten to your IP before apply
}
