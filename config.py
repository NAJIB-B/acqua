from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    # Intaris Database Configuration
    # Support both DB_* (from properties file) and POSTGRES_* (legacy) environment variables
    # pydantic-settings reads from environment, so we check both variable names
    intaris_db_host: str = Field(default="govcon-1.cwjbmcfdk9qo.us-east-1.rds.amazonaws.com", alias="DB_HOST")
    intaris_db_port: int = Field(default=5432, alias="DB_PORT")
    intaris_db_name: str = Field(default="postgres", alias="DB_NAME")
    intaris_db_user: str = Field(default="alpha", alias="DB_USER")
    intaris_db_password: str = Field(default="5t3r2i66123", alias="DB_PASSWORD")

    # Application Configuration
    app_host: str = Field("0.0.0.0", alias="HOSTNAME")
    auth_port: int = Field(default=10902, alias="AUTH_SERVICE_PORT")
    debug: bool = Field(default=True, alias="DEBUG")

    # Security Configuration
    secret_key: str = Field("dev-secret-key-change-in-production", alias="SECRET_KEY")
    algorithm: str = Field("HS256", alias="ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(default=7, alias="REFRESH_TOKEN_EXPIRE_DAYS")

    # Encryption Configuration
    encryption_key: str = Field("&ENCRYPTION_KEY;", alias="ENCRYPTION_KEY")
    encryption_salt: str = Field("&ENCRYPTION_SALT;", alias="ENCRYPTION_SALT")

    # SSL Configuration
    ssl_cert_file: Optional[str] = None
    ssl_key_file: Optional[str] = None

    # Email Configuration
    smtp_server: str = Field("", alias="SMTP_SERVER")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_username: str = Field("", alias="SMTP_USERNAME")
    smtp_password: str = Field("", alias="SMTP_PASSWORD")
    smtp_use_tls: bool = Field(default=True, alias="SMTP_USE_TLS")

    # Important URLs
    frontend_url: str = Field("http://localhost:10900", alias="FRONTEND_URL")
    notification_service_base_url: str = Field("http://localhost:10902", alias="NOTIFICATION_SERVICE_URL")

    # VAPID Keys for Push Notifications
    vapid_public_key: str = Field("", alias="VAPID_PUBLIC_KEY")
    vapid_private_key: str = Field("", alias="VAPID_PRIVATE_KEY")

    # CORS Configuration (from .env)
    cors_origins: str = Field(default="", alias="CORS_ORIGINS")
    cors_allow_credentials: bool = Field(default=True, alias="CORS_ALLOW_CREDENTIALS")
    cors_allow_methods: str = Field(default="*", alias="CORS_ALLOW_METHODS")
    cors_allow_headers: str = Field(default="*", alias="CORS_ALLOW_HEADERS")

    # Logging Configuration
    log_level: str = Field("INFO", alias="LOG_LEVEL")
    log_file: str = Field("logs/backend.log", alias="LOG_FILE")

    # Stripe Configuration
    stripe_secret_key: str = Field("", alias="STRIPE_SECRET_KEY")
    stripe_publishable_key: str = Field("", alias="STRIPE_PUBLISHABLE_KEY")
    stripe_webhook_secret: str = Field("", alias="STRIPE_WEBHOOK_SECRET")
    payment_success_url: str = Field("", alias="PAYMENT_SUCCESS_URL")
    payment_cancel_url: str = Field("", alias="PAYMENT_CANCEL_URL")
    return_url: str = Field("", alias="RETURN_URL")

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields in environment

settings = Settings()

def get_intaris_db_url() -> str:
    """Get the database URL for intaris database"""
    return f"postgresql+asyncpg://{settings.intaris_db_user}:{settings.intaris_db_password}@{settings.intaris_db_host}:{settings.intaris_db_port}/{settings.intaris_db_name}"

