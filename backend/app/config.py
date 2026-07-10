"""Application settings, loaded from environment / .env file."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "AI-First CRM — HCP Module"

    # Database — any SQLAlchemy URL (Postgres by default, MySQL supported)
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/hcp_crm"

    # Groq LLM
    groq_api_key: str = ""
    # Agent (tool-calling) model. gemma2-9b-it was retired by Groq (Aug 2025);
    # the assignment permits llama-3.3-70b-versatile, which we default to.
    groq_model: str = "llama-3.3-70b-versatile"
    # Model used for structured summarization / entity extraction.
    groq_extraction_model: str = "llama-3.3-70b-versatile"

    # CORS — comma-separated origins
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def llm_enabled(self) -> bool:
        return bool(self.groq_api_key and self.groq_api_key != "your_groq_api_key_here")


settings = Settings()
