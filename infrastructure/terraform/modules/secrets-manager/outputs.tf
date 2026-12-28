output "db_password_secret_arn" {
  value = module.nexusai-module-secrets-dbpassword.secret_arn
}

output "db_password_secret_name" {
  value = module.nexusai-module-secrets-dbpassword.secret_id
}
