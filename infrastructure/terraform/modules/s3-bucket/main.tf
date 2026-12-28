# Wraps the official terraform-aws-modules S3 bucket module
module "nexusai-module-s3-documentstore" {
  source  = "terraform-aws-modules/s3-bucket/aws"
  version = "~> 4.1"

  bucket        = var.bucket_name
  force_destroy = true # dev teardown; set false in prod

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true

  versioning = {
    enabled = true
  }

  server_side_encryption_configuration = {
    rule = {
      apply_server_side_encryption_by_default = {
        sse_algorithm = "AES256"
      }
    }
  }

  tags = { Name = "NexusAI-${var.environment}-s3-DocumentStore", Application = "NexusAI" }
}
