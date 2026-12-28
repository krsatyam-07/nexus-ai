from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    app_env: str = "development"
    log_level: str = "INFO"
    secret_key: str = "change-me"

    # AWS
    aws_region: str = "us-east-1"

    # Bedrock
    bedrock_chat_model: str = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
    bedrock_embedding_model: str = "amazon.titan-embed-text-v2:0"

    # Database
    database_url: str = "postgresql+psycopg://nexus:nexus@db:5432/nexus"

    # S3
    s3_bucket: str = ""

    # SQS
    sqs_queue_url: str = ""

    # Cognito
    cognito_user_pool_id: str = ""
    cognito_client_id: str = ""
    cognito_region: str = "us-east-1"

    # Langfuse
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3001"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


settings = Settings()
