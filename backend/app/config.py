from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Agent Passport API"
    app_env: str = "dev"
    database_url: str = "sqlite:///./agent_passport.db"
    jwt_secret: str = "replace-with-strong-secret"
    jwt_algorithm: str = "HS256"
    passport_default_ttl_minutes: int = 20
    policy_file: str = "./policies/policy_v1.yaml"


@lru_cache
def get_settings() -> Settings:
    return Settings()
