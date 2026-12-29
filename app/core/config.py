from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Webhook Inspector"
    APP_ENV: str = "development"
    DEBUG: bool = True
    DATABASE_URL: str = "sqlite:///./webhook_inspector.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    WEBHOOK_REQUEST_RETENTION_DAYS: int = 30
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.APP_ENV == "production":
            if self.DEBUG:
                raise ValueError("Debug must be False in production")
            if not self.DATABASE_URL.startswith("postgresql"):
                raise ValueError("Production requires a PostgreSQL database")
            if not self.REDIS_URL.startswith(("redis://", "rediss://")):
                raise ValueError("Production requires a valid Redis URL")
        return self


settings = Settings()
