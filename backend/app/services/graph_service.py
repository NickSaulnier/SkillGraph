from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Experience, Skill, SkillExperience, SkillRelation, User
from app.schemas import GraphEdge, GraphNode, GraphResponse


async def build_graph_for_user(
    db: AsyncSession,
    user: User,
    year_from: int | None = None,
    year_to: int | None = None,
    category: str | None = None,
) -> GraphResponse:
    skills_r = await db.execute(select(Skill).where(Skill.user_id == user.id))
    skills = list(skills_r.scalars().all())

    exp_r = await db.execute(select(Experience).where(Experience.user_id == user.id))
    experiences = list(exp_r.scalars().all())

    rel_r = await db.execute(select(SkillRelation).where(SkillRelation.user_id == user.id))
    relations = list(rel_r.scalars().all())

    links: list[SkillExperience] = []
    if skills:
        ids = [s.id for s in skills]
        se_r = await db.execute(select(SkillExperience).where(SkillExperience.skill_id.in_(ids)))
        links = list(se_r.scalars().all())

    def exp_in_range(e: Experience) -> bool:
        if year_from is None and year_to is None:
            return True
        y = e.start_date.year if e.start_date else None
        if y is None:
            return True
        if year_from is not None and y < year_from:
            return False
        if year_to is not None and y > year_to:
            return False
        return True

    exp_filtered = [e for e in experiences if exp_in_range(e)]
    exp_ids = {e.id for e in exp_filtered}

    nodes: list[GraphNode] = []
    for s in skills:
        if category and category.lower() not in s.canonical_name.lower():
            continue
        nodes.append(
            GraphNode(
                id=f"skill-{s.id}",
                type="skill",
                label=s.canonical_name,
                data={"canonical_name": s.canonical_name},
            )
        )

    for e in exp_filtered:
        nodes.append(
            GraphNode(
                id=f"exp-{e.id}",
                type="experience",
                label=e.title,
                data={"org": e.org, "start": str(e.start_date) if e.start_date else None},
            )
        )

    edges: list[GraphEdge] = []
    for link in links:
        if link.experience_id not in exp_ids:
            continue
        edges.append(
            GraphEdge(
                id=f"used-{link.skill_id}-{link.experience_id}",
                source=f"skill-{link.skill_id}",
                target=f"exp-{link.experience_id}",
                label="USED_IN",
                data={
                    "years": link.years_inferred,
                    "confidence": link.confidence,
                },
            )
        )

    for r in relations:
        edges.append(
            GraphEdge(
                id=f"rel-{r.id}",
                source=f"skill-{r.from_skill_id}",
                target=f"skill-{r.to_skill_id}",
                label=r.relation_type,
                data={"confidence": r.confidence},
            )
        )

    return GraphResponse(nodes=nodes, edges=edges)
