from fastapi import HTTPException
from openai import AsyncOpenAI

from app.config import settings


def active_chat_model() -> str:
    if settings.ai_provider == "ollama":
        return settings.ollama_chat_model
    return settings.extraction_model


def active_embedding_model() -> str:
    if settings.ai_provider == "ollama":
        return settings.ollama_embedding_model
    return settings.embedding_model


def is_provider_configured() -> bool:
    if settings.ai_provider == "ollama":
        return bool(settings.ollama_base_url and settings.ollama_chat_model and settings.ollama_embedding_model)
    return bool(settings.openai_api_key)


def provider_status_message() -> str:
    if settings.ai_provider == "ollama":
        return "Ollama provider is active."
    if settings.openai_api_key:
        return "OpenAI provider is active."
    return "OpenAI provider is selected but OPENAI_API_KEY is missing."


def get_ai_client() -> AsyncOpenAI:
    if settings.ai_provider == "ollama":
        # Ollama's OpenAI-compatible API does not require a real key.
        return AsyncOpenAI(api_key="ollama", base_url=settings.ollama_base_url)

    if settings.openai_api_key:
        return AsyncOpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url or None)

    if settings.enable_openai_fallback:
        if not settings.openai_api_key:
            raise HTTPException(
                status_code=503,
                detail="OpenAI fallback is enabled but OPENAI_API_KEY is missing.",
            )
        return AsyncOpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url or None)

    raise HTTPException(
        status_code=503,
        detail="AI provider is OpenAI but OPENAI_API_KEY is not configured.",
    )
