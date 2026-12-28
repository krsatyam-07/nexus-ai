output "bucket_name" {
  value = module.nexusai-module-s3-documentstore.s3_bucket_id
}

output "bucket_arn" {
  value = module.nexusai-module-s3-documentstore.s3_bucket_arn
}
