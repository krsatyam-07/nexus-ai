resource "aws_cognito_user_pool" "main" {
  name = "NexusAI-${var.environment}-cognito-UserPool"

  username_attributes      = ["email"]
  auto_verified_attributes = ["email"]

  password_policy {
    minimum_length    = 8
    require_lowercase = true
    require_uppercase = true
    require_numbers   = true
    require_symbols   = false
  }

  account_recovery_setting {
    recovery_mechanism {
      name     = "verified_email"
      priority = 1
    }
  }

  tags = { Name = "NexusAI-${var.environment}-cognito-UserPool", Application = "NexusAI" }
}

resource "aws_cognito_user_pool_client" "web" {
  name         = "NexusAI-${var.environment}-cognito-WebClient"
  user_pool_id = aws_cognito_user_pool.main.id

  generate_secret                      = false # SPA — use PKCE, no secret
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid", "email", "profile"]
  callback_urls                        = var.callback_urls
  logout_urls                          = var.logout_urls
  supported_identity_providers         = ["COGNITO"]

  prevent_user_existence_errors = "ENABLED"
}

resource "aws_cognito_user_pool_domain" "main" {
  # Cognito domain prefix must be lowercase
  domain       = "nexusai-${var.account_id}"
  user_pool_id = aws_cognito_user_pool.main.id
}
