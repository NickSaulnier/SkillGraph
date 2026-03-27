from typing import Annotated

from fastapi import APIRouter, Depends, Response
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.routers.deps import get_current_user
from app.schemas import JobAnalyzeRequest, JobAnalyzeResponse, RecommendRequest, RecommendResponse, RecommendationItem
from app.services.ai_provider import get_ai_client
from app.services.jobs_service import analyze_job, recommend_for_target

router = APIRouter(tags=["jobs"])


@router.post("/jobs/analyze", response_model=JobAnalyzeResponse)
async def jobs_analyze(
    body: JobAnalyzeRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    client: Annotated[AsyncOpenAI, Depends(get_ai_client)],
    response: Response,
):
    user, new_key = await get_current_user(db, body.session_key)
    if new_key:
        response.headers["X-Session-Key"] = new_key
    match_pct, overlap, missing, rationale = await analyze_job(db, user, body.job_description, client)
    return JobAnalyzeResponse(
        match_percent=match_pct,
        overlapping_skills=overlap,
        missing_skills=missing,
        rationale=rationale,
    )


@router.post("/recommendations", response_model=RecommendResponse)
async def recommendations(
    body: RecommendRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    client: Annotated[AsyncOpenAI, Depends(get_ai_client)],
    response: Response,
):
    user, new_key = await get_current_user(db, body.session_key)
    if new_key:
        response.headers["X-Session-Key"] = new_key
    raw = await recommend_for_target(db, user, body.target_role_or_text, client)
    items = [
        RecommendationItem(
            skill=str(r.get("skill", "")),
            rationale=str(r.get("rationale", "")),
            unlocks=list(r.get("unlocks") or []) if isinstance(r.get("unlocks"), list) else [],
        )
        for r in raw
    ]
    return RecommendResponse(items=items)
