# Wraps the official terraform-aws-modules security group module
module "nexusai-module-sg-app" {
  source  = "terraform-aws-modules/security-group/aws"
  version = "~> 5.2"

  name        = "NexusAI-${var.environment}-sg-App"
  description = "NexusAI application server - HTTP/HTTPS public, SSH admin only"
  vpc_id      = var.vpc_id

  ingress_cidr_blocks = ["0.0.0.0/0"]
  ingress_rules       = ["http-80-tcp", "https-443-tcp"]

  ingress_with_cidr_blocks = [
    {
      description = "SSH from admin IP only"
      rule        = "ssh-tcp"
      cidr_blocks = var.admin_cidr
    }
  ]

  egress_rules = ["all-all"]

  tags = { Name = "NexusAI-${var.environment}-sg-App", Application = "NexusAI" }
}

module "nexusai-module-sg-k3s" {
  source  = "terraform-aws-modules/security-group/aws"
  version = "~> 5.2"

  name        = "NexusAI-${var.environment}-sg-K3s"
  description = "k3s cluster - intra-node traffic + public HTTP/HTTPS"
  vpc_id      = var.vpc_id

  ingress_cidr_blocks = ["0.0.0.0/0"]
  ingress_rules       = ["http-80-tcp", "https-443-tcp"]

  ingress_with_cidr_blocks = [
    {
      description = "SSH from admin IP only"
      rule        = "ssh-tcp"
      cidr_blocks = var.admin_cidr
    }
  ]

  ingress_with_self = [
    {
      description = "All traffic between cluster nodes"
      rule        = "all-all"
      self        = true
    }
  ]

  egress_rules = ["all-all"]

  tags = { Name = "NexusAI-${var.environment}-sg-K3s", Application = "NexusAI" }
}
