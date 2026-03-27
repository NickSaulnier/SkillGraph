from openai import AsyncOpenAI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Skill, SkillRelation, User
from app.services.embeddings import embed_single
from app.services.llm_service import chat_json, recommend_next_skills
from app.util_vec import cosine_similarity


async def analyze_job(
    db: AsyncSession,
    user: User,
    job_description: str,
    client: AsyncOpenAI,
) -> tuple[float, list[str], list[str], str]:
    skills_r = await db.execute(select(Skill).where(Skill.user_id == user.id))
    user_skills = list(skills_r.scalars().all())
    if not user_skills:
        return 0.0, [], [], "No skills in profile yet. Ingest a resume first."

    jd_vec = await embed_single(client, job_description, settings.embedding_dimension)
    names_from_jd = await _extract_skill_keywords(client, job_description)

    user_vecs = [s.embedding for s in user_skills if s.embedding]
    if not user_vecs:
        return 10.0, [], names_from_jd[:20], "Profile skills have no embeddings; keyword comparison only."

    sims = [cosine_similarity(jd_vec, uv) for uv in user_vecs]
    pool = max(sims) if sims else 0.0
    match_pct = max(0.0, min(100.0, pool * 100))

    user_names_lower = {s.canonical_name.lower() for s in user_skills}
    overlapping = [n for n in names_from_jd if n.lower() in user_names_lower]
    missing = [n for n in names_from_jd if n.lower() not in user_names_lower][:25]

    rationale = (
        f"Compared job text embedding to {len(user_vecs)} profile skill vectors; "
        f"max cosine similarity {pool:.2f}. Keyword overlap: {len(overlapping)} terms."
    )
    return match_pct, overlapping[:20], missing, rationale


async def _extract_skill_keywords(client: AsyncOpenAI, job_description: str) -> list[str]:
    data = await chat_json(
        client=client,
        messages=[
            {
                "role": "user",
                "content": f"""List technical and professional skills/tools mentioned in this job description.
Return JSON: {{"skills":[string]}}
Use normalized names (e.g. TypeScript, not TS). Max 40 items.

Job description:
{job_description[:12000]}""",
            }
        ],
        temperature=0.1,
    )
    skills = data.get("skills") if isinstance(data, dict) else None
    if not isinstance(skills, list):
        return []
    return [str(x) for x in skills if x]


async def recommend_for_target(
    db: AsyncSession,
    user: User,
    target: str,
    client: AsyncOpenAI,
) -> list[dict]:
    skills_r = await db.execute(select(Skill).where(Skill.user_id == user.id))
    user_skills = list(skills_r.scalars().all())
    summary = ", ".join(s.canonical_name for s in user_skills[:60])
    if not summary:
        summary = "(none)"

    rel_r = await db.execute(select(SkillRelation).where(SkillRelation.user_id == user.id).limit(30))
    rels = list(rel_r.scalars().all())
    edge_bits = [f"{r.from_skill_id}->{r.to_skill_id}:{r.relation_type}" for r in rels[:15]]
    graph_edges_summary = "; ".join(edge_bits) if edge_bits else "none"

    raw = await recommend_next_skills(client, summary, target, graph_edges_summary)
    return raw
