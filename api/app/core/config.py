from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Onboarding Agent API"
    app_env: str = "dev"
    api_prefix: str = "/api/v1"

    secret_key: str = "replace-this-with-a-long-random-secret"
    access_token_expire_minutes: int = 720

    database_url: str = "sqlite:///./onboarding.db"
    upload_dir: str = "./data/uploads"

    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: str = ""
    chat_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-large"
    embedding_dim: int = 3072

    rag_chunk_size: int = 700
    rag_chunk_overlap: int = 120
    rag_context_token_budget: int = 3500
    rag_index_version_active: str = "hybrid"

    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        raw = (self.cors_origins or "").strip()
        if not raw:
            return ["http://localhost:3000"]
        if raw.startswith("[") and raw.endswith("]"):
            try:
                import json

                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            except Exception:
                pass
        return [origin.strip() for origin in raw.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
