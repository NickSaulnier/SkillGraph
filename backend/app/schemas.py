from datetime import date
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class ExtractedSkill(BaseModel):
    name: str
    years: float | None = None
    contexts: list[str] = Field(default_factory=list)
    category: str | None = None


class ExtractedExperience(BaseModel):
    title: str
    org: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    summary: str | None = None
    skill_names: list[str] = Field(default_factory=list)


class ExtractionResult(BaseModel):
    skills: list[ExtractedSkill] = Field(default_factory=list)
    experiences: list[ExtractedExperience] = Field(default_factory=list)


class IngestTextRequest(BaseModel):
    text: str = Field(..., min_length=20)
    session_key: str | None = None


class IngestResponse(BaseModel):
    ingestion_id: UUID
    skills_created: int
    experiences_created: int
    message: str


class SkillOut(BaseModel):
    id: UUID
    canonical_name: str
    aliases: list[str] | None
    years_inferred: float | None = None
    confidence: float | None = None
    contexts: list[str] | None = None

    model_config = {"from_attributes": True}


class ExperienceOut(BaseModel):
    id: UUID
    title: str
    org: str | None
    start_date: date | None
    end_date: date | None

    model_config = {"from_attributes": True}


class GraphNode(BaseModel):
    id: str
    type: str
    label: str
    data: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    label: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class GraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class JobAnalyzeRequest(BaseModel):
    job_description: str = Field(..., min_length=30)
    session_key: str | None = None


class JobAnalyzeResponse(BaseModel):
    match_percent: float
    overlapping_skills: list[str]
    missing_skills: list[str]
    rationale: str


class RecommendRequest(BaseModel):
    target_role_or_text: str = Field(..., min_length=10)
    session_key: str | None = None


class RecommendationItem(BaseModel):
    skill: str
    rationale: str
    unlocks: list[str] = Field(default_factory=list)


class RecommendResponse(BaseModel):
    items: list[RecommendationItem]


class HealthResponse(BaseModel):
    status: str
    prompt_version: str
    openai_configured: bool = False
    ai_provider: str = "openai"
    provider_configured: bool = False
    active_chat_model: str = ""
    active_embedding_model: str = ""
    provider_message: str = ""
