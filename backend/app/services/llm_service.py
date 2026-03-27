import json
from typing import Any

from openai import AsyncOpenAI

from app.services.ai_provider import active_chat_model
from app.schemas import ExtractionResult


EXTRACTION_SYSTEM = """You extract structured career data from resume or profile text.
Return ONLY valid JSON matching this shape:
{
  "skills": [ { "name": string, "years": number or null, "contexts": string[], "category": string or null } ],
  "experiences": [ {
    "title": string,
    "org": string or null,
    "start_date": "YYYY-MM" or "YYYY" or null,
    "end_date": same format or "present" or null,
    "summary": string or null,
    "skill_names": string[]
  } ]
}
Normalize skill names to common industry terms (e.g. "JavaScript" not "JS" when obvious).
Include all technical and professional skills mentioned."""


async def extract_profile(client: AsyncOpenAI, raw_text: str) -> ExtractionResult:
    user_content = f"Resume/profile text:\n\n{raw_text[:120000]}"
    data = await chat_json(
        client=client,
        messages=[
            {"role": "system", "content": EXTRACTION_SYSTEM},
            {"role": "user", "content": user_content},
        ],
        temperature=0.2,
    )
    return ExtractionResult.model_validate(data)


async def infer_relations(
    client: AsyncOpenAI, skill_names: list[str]
) -> list[dict[str, Any]]:
    if len(skill_names) < 2:
        return []
    names = ", ".join(skill_names[:80])
    prompt = f"""Given these skills from one person's graph: {names}
Return JSON object: {{"edges":[{{"from":string,"to":string,"type":"RELATED_TO"|"PREREQUISITE_OF","confidence":0-1}}]}}
Only include pairs where there is a clear learning or technology relationship. Max 40 edges."""

    data = await chat_json(
        client=client,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    edges = data.get("edges") if isinstance(data, dict) else None
    if not isinstance(edges, list):
        return []
    out: list[dict[str, Any]] = []
    for e in edges:
        if not isinstance(e, dict):
            continue
        if e.get("from") and e.get("to") and e.get("type") in ("RELATED_TO", "PREREQUISITE_OF"):
            out.append(
                {
                    "from": str(e["from"]),
                    "to": str(e["to"]),
                    "type": str(e["type"]),
                    "confidence": float(e.get("confidence") or 0.7),
                }
            )
    return out


async def recommend_next_skills(
    client: AsyncOpenAI,
    skill_summary: str,
    target: str,
    graph_edges_summary: str,
) -> list[dict[str, Any]]:
    prompt = f"""Current skills (summary): {skill_summary}
Target role or job focus: {target}
Known relationships in graph: {graph_edges_summary}

Return JSON: {{"items":[{{"skill":string,"rationale":string,"unlocks":[string]}}]}}
Suggest 3-6 concrete skills to learn next, ordered by impact. Ground rationale in prerequisites and common career paths. Be specific, not generic."""

    data = await chat_json(
        client=client,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
    )
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return []
    return [i for i in items if isinstance(i, dict) and i.get("skill")]


def _load_json_text(text: str) -> dict[str, Any]:
    cleaned = (text or "{}").strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    return {}


async def chat_json(
    client: AsyncOpenAI,
    messages: list[dict[str, str]],
    temperature: float = 0.2,
) -> dict[str, Any]:
    """
    Request JSON output from provider; if response_format is unsupported (common in
    some local models), retry without it and parse best-effort JSON.
    """
    model = active_chat_model()
    try:
        resp = await client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        return _load_json_text(resp.choices[0].message.content or "{}")
    except Exception:
        resp = await client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
        )
        return _load_json_text(resp.choices[0].message.content or "{}")
