output "user_pool_id" {
  value = aws_cognito_user_pool.main.id
}

output "client_id" {
  value = aws_cognito_user_pool_client.web.id
}

output "cognito_domain" {
  value = "nexusai-${var.account_id}.auth.${data.aws_region.current.name}.amazoncognito.com"
}

data "aws_region" "current" {}
