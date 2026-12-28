terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  # S3 bucket names must be lowercase. Create this bucket manually before
  # `terraform init`, e.g. "nexusai-tfstate-<your-account-id>" for uniqueness.
  backend "s3" {
    bucket = "nexusai-tfstate-604981384368"
    key    = "dev/terraform.tfstate"
    region = "us-east-1"
  }
}

provider "aws" {
  region = var.aws_region
}

# ── Network ──────────────────────────────────────────────────────────
module "vpc" {
  source      = "../../modules/vpc"
  environment = var.environment
  aws_region  = var.aws_region
}

module "security_group" {
  source      = "../../modules/security-group"
  environment = var.environment
  vpc_id      = module.vpc.vpc_id
  admin_cidr  = var.admin_cidr
}

# ── Storage & Messaging ──────────────────────────────────────────────
module "s3_bucket" {
  source      = "../../modules/s3-bucket"
  environment = var.environment
  bucket_name = var.s3_bucket
}

module "sqs_queue" {
  source      = "../../modules/sqs-queue"
  environment = var.environment
}

module "ecr_repository" {
  source      = "../../modules/ecr-repository"
  environment = var.environment
}

module "secrets_manager" {
  source      = "../../modules/secrets-manager"
  environment = var.environment
}

# ── Identity ─────────────────────────────────────────────────────────
module "iam_role" {
  source        = "../../modules/iam-role"
  environment   = var.environment
  s3_bucket     = module.s3_bucket.bucket_name
  account_id    = var.account_id
  aws_region    = var.aws_region
  github_repo   = var.github_repo
  sqs_queue_arn = module.sqs_queue.queue_arn
}

module "cognito_user_pool" {
  source        = "../../modules/cognito-user-pool"
  environment   = var.environment
  account_id    = var.account_id
  callback_urls = var.cognito_callback_urls
  logout_urls   = var.cognito_logout_urls
}

# ── Compute ──────────────────────────────────────────────────────────
module "ec2_instance" {
  source            = "../../modules/ec2-instance"
  environment       = var.environment
  ami_id            = var.ami_id
  instance_type     = var.instance_type
  key_name          = var.key_name
  subnet_id         = module.vpc.public_subnet_id
  security_group_id = module.security_group.ec2_sg_id
  instance_profile  = module.iam_role.instance_profile_name
}

# ── Monitoring ───────────────────────────────────────────────────────
module "monitoring" {
  source           = "../../modules/budgets-cloudwatch"
  environment      = var.environment
  alert_email      = var.alert_email
  budget_limit_usd = var.budget_limit_usd
  ec2_instance_id  = module.ec2_instance.instance_id
}

# ── Workflows ────────────────────────────────────────────────────────
module "step_function" {
  source        = "../../modules/step-functions"
  environment   = var.environment
  sqs_queue_url = module.sqs_queue.queue_url
  sqs_queue_arn = module.sqs_queue.queue_arn
}
