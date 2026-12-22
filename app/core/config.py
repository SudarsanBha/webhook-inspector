from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "Webhook Inspector"
    APP_ENV: str = "developement"
    DEBUG: bool = True
    DATABASE_URL: str = "sqlite:///./webhook_inspector.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    WEBHOOK_REQUEST_RETENTION_DAYS: int = 30
    SECRET_KEY: str = "developement-only-change-this-secret"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    model_config=SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive = True,
        extra="ignore",
    )

settings = Settings()