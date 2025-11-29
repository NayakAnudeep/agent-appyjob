"""Application settings and environment configuration."""
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # API Keys
    anthropic_api_key: str = Field(..., env="ANTHROPIC_API_KEY")

    # Jobright credentials
    jobright_email: str = Field(..., env="JOBRIGHT_EMAIL")
    jobright_password: str = Field(..., env="JOBRIGHT_PASSWORD")

    # Browser settings
    headless: bool = Field(default=False, env="HEADLESS")
    manual_login: bool = Field(default=False, env="MANUAL_LOGIN")  # if true, wait for user to log in manually
    vision_only: bool = Field(default=False, env="VISION_ONLY")  # if true, skip DOM and use vision-only filling

    # Application limits
    max_applications_per_session: int = Field(default=10, env="MAX_APPLICATIONS_PER_SESSION")
    application_delay_seconds: int = Field(default=30, env="APPLICATION_DELAY_SECONDS")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()
