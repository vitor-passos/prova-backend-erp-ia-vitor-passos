from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    redis_url: str = "redis://redis:6379/0"
    jwt_secret: str
    jwt_expire_minutes: int = 60
    admin_email: str
    admin_password: str
    cache_ttl_seconds: int = 60
    estoque_baixo_limite: int = 5

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
