from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.routers.deps import get_current_user
from app.schemas import IngestResponse, IngestTextRequest
from app.services.ai_provider import get_ai_client
from app.services.ingest_pipeline import run_ingestion
from app.services.pdf_extract import extract_text_from_pdf

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("/text", response_model=IngestResponse)
async def ingest_text(
    body: IngestTextRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    client: Annotated[AsyncOpenAI, Depends(get_ai_client)],
    response: Response,
):
    user, new_key = await get_current_user(db, body.session_key)
    if new_key:
        response.headers["X-Session-Key"] = new_key
    try:
        n_skills, n_exp, run_id, _ = await run_ingestion(db, user, body.text, client)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return IngestResponse(
        ingestion_id=run_id,
        skills_created=n_skills,
        experiences_created=n_exp,
        message="Ingestion complete",
    )


@router.post("/file", response_model=IngestResponse)
async def ingest_file(
    db: Annotated[AsyncSession, Depends(get_db)],
    client: Annotated[AsyncOpenAI, Depends(get_ai_client)],
    response: Response,
    file: UploadFile = File(...),
    session_key: Annotated[str | None, Form()] = None,
):
    data = await file.read()
    ct = (file.content_type or "").lower()
    filename = (file.filename or "").lower()
    if "pdf" in ct or filename.endswith(".pdf"):
        text = extract_text_from_pdf(data)
    else:
        text = data.decode("utf-8", errors="replace")
    if len(text.strip()) < 20:
        raise HTTPException(status_code=400, detail="Could not extract enough text from file")
    user, new_key = await get_current_user(db, session_key)
    if new_key:
        response.headers["X-Session-Key"] = new_key
    try:
        n_skills, n_exp, run_id, _ = await run_ingestion(db, user, text, client)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return IngestResponse(
        ingestion_id=run_id,
        skills_created=n_skills,
        experiences_created=n_exp,
        message="Ingestion complete",
    )
