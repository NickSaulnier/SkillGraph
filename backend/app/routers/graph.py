from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Experience, Skill, SkillExperience
from app.routers.deps import get_user_for_read
from app.schemas import ExperienceOut, GraphResponse, SkillOut
from app.services.graph_service import build_graph_for_user

router = APIRouter(prefix="/graph", tags=["graph"])


@router.get("", response_model=GraphResponse)
async def get_graph(
    db: Annotated[AsyncSession, Depends(get_db)],
    x_session_key: Annotated[str | None, Header()] = None,
    year_from: int | None = Query(None),
    year_to: int | None = Query(None),
    category: str | None = Query(None),
):
    user = await get_user_for_read(db, x_session_key)
    if not user:
        return GraphResponse(nodes=[], edges=[])
    return await build_graph_for_user(db, user, year_from=year_from, year_to=year_to, category=category)


@router.get("/skills", response_model=list[SkillOut])
async def list_skills(
    db: Annotated[AsyncSession, Depends(get_db)],
    x_session_key: Annotated[str | None, Header()] = None,
):
    user = await get_user_for_read(db, x_session_key)
    if not user:
        return []
    r = await db.execute(select(Skill).where(Skill.user_id == user.id))
    skills = list(r.scalars().all())
    out: list[SkillOut] = []
    for s in skills:
        se = await db.execute(
            select(SkillExperience).where(SkillExperience.skill_id == s.id).limit(1)
        )
        link = se.scalar_one_or_none()
        out.append(
            SkillOut(
                id=s.id,
                canonical_name=s.canonical_name,
                aliases=s.aliases if isinstance(s.aliases, list) else None,
                years_inferred=link.years_inferred if link else None,
                confidence=link.confidence if link else None,
                contexts=link.contexts if link and isinstance(link.contexts, list) else None,
            )
        )
    return out


@router.get("/experiences", response_model=list[ExperienceOut])
async def list_experiences(
    db: Annotated[AsyncSession, Depends(get_db)],
    x_session_key: Annotated[str | None, Header()] = None,
):
    user = await get_user_for_read(db, x_session_key)
    if not user:
        return []
    r = await db.execute(select(Experience).where(Experience.user_id == user.id))
    rows = list(r.scalars().all())
    return [ExperienceOut.model_validate(x) for x in rows]
