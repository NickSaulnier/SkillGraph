import hashlib
import uuid
from collections import defaultdict

from openai import AsyncOpenAI
from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Experience, IngestionRun, Skill, SkillExperience, SkillRelation, User
from app.schemas import ExtractionResult
from app.services.embeddings import embed_texts
from app.services.llm_service import extract_profile, infer_relations
from app.util_dates import parse_flex_date


def _canonical_name(name: str) -> str:
    return " ".join(name.strip().split())


async def clear_user_graph(db: AsyncSession, user: User) -> None:
    await db.execute(delete(SkillRelation).where(SkillRelation.user_id == user.id))
    await db.execute(delete(Experience).where(Experience.user_id == user.id))
    await db.execute(delete(Skill).where(Skill.user_id == user.id))
    await db.flush()


async def _read_db_embedding_dimension(db: AsyncSession) -> int | None:
    q = text(
        """
        SELECT a.atttypmod
        FROM pg_attribute a
        JOIN pg_class c ON c.oid = a.attrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relname = 'skills'
          AND a.attname = 'embedding'
          AND a.attnum > 0
          AND NOT a.attisdropped
        LIMIT 1
        """
    )
    r = await db.execute(q)
    typmod = r.scalar_one_or_none()
    if typmod is None:
        return None
    # pgvector stores dimension in typmod as dim + 4
    if isinstance(typmod, int) and typmod > 4:
        return typmod - 4
    return None


async def run_ingestion(
    db: AsyncSession,
    user: User,
    raw_text: str,
    client: AsyncOpenAI,
) -> tuple[int, int, uuid.UUID, ExtractionResult]:
    extracted = await extract_profile(client, raw_text)
    h = hashlib.sha256(raw_text.encode()).hexdigest()
    run = IngestionRun(
        user_id=user.id,
        raw_hash=h,
        model=settings.extraction_model,
        prompt_version=settings.prompt_version,
        extracted_json=extracted.model_dump(mode="json"),
    )
    db.add(run)
    await db.flush()

    await clear_user_graph(db, user)

    key_to_id: dict[str, uuid.UUID] = {}
    unique_names: list[tuple[str, str]] = []
    for s in extracted.skills:
        cn = _canonical_name(s.name)
        if not cn:
            continue
        k = cn.lower()
        if k not in key_to_id:
            key_to_id[k] = uuid.uuid4()
            unique_names.append((k, cn))

    embeddings_by_key: dict[str, list[float]] = {}
    db_embedding_dimension = await _read_db_embedding_dimension(db)
    if unique_names:
        vecs = await embed_texts(client, [x[1] for x in unique_names])
        if vecs and db_embedding_dimension and len(vecs[0]) != db_embedding_dimension:
            vecs = [[] for _ in vecs]
        for (k, _), v in zip(unique_names, vecs, strict=True):
            embeddings_by_key[k] = v or None

    skill_rows: dict[str, Skill] = {}
    for k, cn in unique_names:
        sk = Skill(
            id=key_to_id[k],
            user_id=user.id,
            canonical_name=cn,
            aliases=[],
            embedding=embeddings_by_key.get(k),
        )
        db.add(sk)
        skill_rows[k] = sk

    await db.flush()

    meta_by_key: dict[str, dict] = defaultdict(
        lambda: {"years": None, "confidence": 0.85, "contexts": []}
    )
    for s in extracted.skills:
        k = _canonical_name(s.name).lower()
        if k not in key_to_id:
            continue
        m = meta_by_key[k]
        if s.years is not None:
            m["years"] = s.years
        m["contexts"] = list({*(m["contexts"] or []), *s.contexts})

    exp_ids: list[tuple[uuid.UUID, str]] = []
    for ex in extracted.experiences:
        eid = uuid.uuid4()
        db.add(
            Experience(
                id=eid,
                user_id=user.id,
                title=_canonical_name(ex.title),
                org=ex.org,
                start_date=parse_flex_date(ex.start_date),
                end_date=parse_flex_date(ex.end_date),
                raw_text=(ex.summary or "")[:8000],
            )
        )
        exp_ids.append((eid, _canonical_name(ex.title).lower()))

    await db.flush()

    linked: set[tuple[str, uuid.UUID]] = set()
    first_exp_id = exp_ids[0][0] if exp_ids else None

    for ex in extracted.experiences:
        ek = _canonical_name(ex.title).lower()
        eid = next((e for e, t in exp_ids if t == ek), None)
        if not eid:
            continue
        for sn in dict.fromkeys(ex.skill_names):
            sk_key = _canonical_name(sn).lower()
            sid = key_to_id.get(sk_key)
            if not sid:
                continue
            m = meta_by_key[sk_key]
            db.add(
                SkillExperience(
                    skill_id=sid,
                    experience_id=eid,
                    years_inferred=m.get("years"),
                    confidence=m.get("confidence"),
                    contexts=m.get("contexts") or None,
                )
            )
            linked.add((sk_key, eid))

    for k in key_to_id:
        if first_exp_id and not any(sk == k for sk, _ in linked):
            m = meta_by_key[k]
            db.add(
                SkillExperience(
                    skill_id=key_to_id[k],
                    experience_id=first_exp_id,
                    years_inferred=m.get("years"),
                    confidence=m.get("confidence"),
                    contexts=m.get("contexts") or None,
                )
            )

    if key_to_id and not exp_ids:
        eid = uuid.uuid4()
        db.add(
            Experience(
                id=eid,
                user_id=user.id,
                title="Inferred profile",
                org=None,
                start_date=None,
                end_date=None,
                raw_text=raw_text[:8000],
            )
        )
        await db.flush()
        for k in key_to_id:
            m = meta_by_key[k]
            db.add(
                SkillExperience(
                    skill_id=key_to_id[k],
                    experience_id=eid,
                    years_inferred=m.get("years"),
                    confidence=m.get("confidence"),
                    contexts=m.get("contexts") or None,
                )
            )

    await db.flush()

    if len(key_to_id) >= 2:
        names = [skill_rows[k].canonical_name for k in skill_rows]
        edges = await infer_relations(client, names)
        name_to_id = {skill_rows[k].canonical_name.lower(): skill_rows[k].id for k in skill_rows}
        for e in edges:
            fa = _canonical_name(e["from"]).lower()
            tb = _canonical_name(e["to"]).lower()
            fid = name_to_id.get(fa)
            tid = name_to_id.get(tb)
            if not fid or not tid or fid == tid:
                continue
            db.add(
                SkillRelation(
                    user_id=user.id,
                    from_skill_id=fid,
                    to_skill_id=tid,
                    relation_type=e["type"],
                    source="llm",
                    confidence=e.get("confidence"),
                )
            )

    await db.commit()
    return len(key_to_id), len(exp_ids), run.id, extracted
