terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.50"
    }
  }

  backend "s3" {
    bucket = "NexusAI-S3-TerraformState"
    key    = "dev/terraform.tfstate"
    region = "us-east-1"
  }
}

provider "aws" {
  region = var.aws_region
}

module "vpc" {
  source      = "../../modules/vpc"
  environment = var.environment
}

module "security_groups" {
  source      = "../../modules/security-groups"
  vpc_id      = module.vpc.vpc_id
  environment = var.environment
}

module "iam" {
  source      = "../../modules/iam"
  environment = var.environment
  s3_bucket   = var.s3_bucket
  account_id  = var.account_id
  aws_region  = var.aws_region
}

module "s3" {
  source      = "../../modules/s3"
  bucket_name = var.s3_bucket
}

module "ecr" {
  source      = "../../modules/ecr"
  environment = var.environment
}

module "cognito" {
  source        = "../../modules/cognito"
  environment   = var.environment
  callback_urls = var.cognito_callback_urls
}

module "ec2" {
  source            = "../../modules/ec2"
  environment       = var.environment
  ami_id            = var.ami_id
  instance_type     = "t3.medium"
  key_name          = var.key_name
  subnet_id         = module.vpc.public_subnet_id
  security_group_id = module.security_groups.ec2_sg_id
  instance_profile  = module.iam.instance_profile_name
}
