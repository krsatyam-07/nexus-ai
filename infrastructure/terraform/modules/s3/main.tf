resource "aws_s3_bucket" "nexus" {
  bucket        = var.bucket_name
  force_destroy = true
  tags          = { Name = "NexusAI-S3-DocumentStore" }
}

resource "aws_s3_bucket_public_access_block" "block" {
  bucket                  = aws_s3_bucket.nexus.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "versioning" {
  bucket = aws_s3_bucket.nexus.id
  versioning_configuration {
    status = "Enabled"
  }
}

output "bucket_name" {
  value = aws_s3_bucket.nexus.bucket
}

output "bucket_arn" {
  value = aws_s3_bucket.nexus.arn
}
