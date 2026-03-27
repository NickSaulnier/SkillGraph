from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve `backend/.env` (directory that contains the `app/` package).
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
_ENV_FILE = _BACKEND_ROOT / ".env"

# Load into os.environ before Settings() is built. Use override=True so values
# from backend/.env win over an empty OPENAI_API_KEY that Windows/IDE often
# injects (which would otherwise block pydantic-settings from using the file).
load_dotenv(_ENV_FILE, override=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE) if _ENV_FILE.is_file() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+asyncpg://skillgraph:skillgraph@localhost:5432/skillgraph"
    ai_provider: Literal["openai", "ollama"] = "openai"
    enable_openai_fallback: bool = False
    openai_api_key: str = ""
    openai_base_url: str | None = None
    ollama_base_url: str = "http://127.0.0.1:11434/v1"
    ollama_chat_model: str = "llama3.1:8b-instruct"
    ollama_embedding_model: str = "nomic-embed-text"
    embedding_dimension: int = 1536
    extraction_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    prompt_version: str = "1"
    skill_merge_threshold: float = 0.92

    @field_validator("openai_api_key", mode="before")
    @classmethod
    def strip_openai_key(cls, v: object) -> str:
        if v is None:
            return ""
        if isinstance(v, str):
            return v.strip().strip('"').strip("'")
        return str(v)


settings = Settings()
