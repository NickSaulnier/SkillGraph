from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import export_routes, graph, ingest, jobs
from app.schemas import HealthResponse
from app.services.ai_provider import (
    active_chat_model,
    active_embedding_model,
    is_provider_configured,
    provider_status_message,
)

app = FastAPI(title="Skill Graph API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingest.router)
app.include_router(graph.router)
app.include_router(jobs.router)
app.include_router(export_routes.router)


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        prompt_version=settings.prompt_version,
        openai_configured=bool(settings.openai_api_key),
        ai_provider=settings.ai_provider,
        provider_configured=is_provider_configured(),
        active_chat_model=active_chat_model(),
        active_embedding_model=active_embedding_model(),
        provider_message=provider_status_message(),
    )
