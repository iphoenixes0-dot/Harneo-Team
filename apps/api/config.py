from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://harneo:harneo_dev@localhost:5432/harneo"
    redis_url: str = "redis://localhost:6379"
    secret_key: str = "dev-secret-change-in-production"
    anthropic_api_key: str = ""
    clerk_secret_key: str = ""
    debug: bool = True
    cors_origins: list[str] = ["http://localhost:3000"]

    retell_api_key: str = ""
    retell_agent_id: str = ""


settings = Settings()
