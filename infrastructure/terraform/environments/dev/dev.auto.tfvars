# Terraform loads this file automatically when running in the dev environment.
aws_region  = "us-east-1"
environment = "dev"
account_id  = "604981384368"

# S3 bucket names must be lowercase and globally unique
s3_bucket = "nexusai-documents-604981384368"

# Amazon Linux 2023 AMI (us-east-1) — refresh with:
# aws ec2 describe-images --owners amazon --filters "Name=name,Values=al2023-ami-*-x86_64" "Name=state,Values=available" --query 'sort_by(Images,&CreationDate)[-1].ImageId' --output text
ami_id   = "ami-034adb10bf3361a71"
key_name = "NexusAI-dev-ec2-KeyPair"

# Your public IP for SSH — get it with: curl -s https://checkip.amazonaws.com
admin_cidr = "49.207.226.128/32" # TODO: tighten to <your-ip>/32

github_repo      = "krsatyam-07/nexus-ai"
alert_email      = "kumarsatyam.2002@gmail.com"
budget_limit_usd = 20

cognito_callback_urls = ["http://localhost:3000/callback"]
cognito_logout_urls   = ["http://localhost:3000"]
