output "vpc_id" {
  value = module.vpc.vpc_id
}

output "ec2_public_ip" {
  value = module.ec2_instance.public_ip
}

output "ecr_registry_url" {
  value = module.ecr_repository.registry_url
}

output "s3_bucket_name" {
  value = module.s3_bucket.bucket_name
}

output "sqs_queue_url" {
  value = module.sqs_queue.queue_url
}

output "cognito_user_pool_id" {
  value = module.cognito_user_pool.user_pool_id
}

output "cognito_client_id" {
  value = module.cognito_user_pool.client_id
}
