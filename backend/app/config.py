from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_port: int = 8000
    service_name: str = "insurance-ai-assistant-backend"
    upload_dir: str = "/app/data/raw"
    embedding_provider: str = "deterministic"
    embedding_model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embedding_dimension: int = 384
    llm_provider: str = "deterministic"
    llm_model_name: str | None = None
    use_llm_answer: bool = False
    llm_api_key: str | None = None
    llm_base_url: str | None = None
    llm_timeout_seconds: float = 30.0
    llm_temperature: float = 0.0
    llm_max_tokens: int = 1500
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    database_host: str = "postgres"
    database_port: int = 5432
    database_name: str = "insurance_ai"
    database_user: str = "insurance_user"
    database_password: str = "insurance_password"
    database_url: str = (
        "postgresql+psycopg2://insurance_user:insurance_password"
        "@postgres:5432/insurance_ai"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
