output "vpc_id" {
  value = module.vpc.vpc_id
}

output "ec2_public_ip" {
  value = module.ec2_instance.public_ip
}

output "ecr_registry_url" {
  value = module.ecr_repository.registry_url
}

output "ecr_repository_urls" {
  value = module.ecr_repository.repository_urls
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

output "cognito_domain" {
  value = module.cognito_user_pool.cognito_domain
}

output "github_actions_role_arn" {
  value = module.iam_role.github_actions_role_arn
}

output "db_password_secret_name" {
  value = module.secrets_manager.db_password_secret_name
}

output "state_machine_arn" {
  value = module.step_function.state_machine_arn
}
