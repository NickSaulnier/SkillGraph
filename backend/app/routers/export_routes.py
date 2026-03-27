from typing import Annotated

from fastapi import APIRouter, Depends, Header
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.routers.deps import get_user_for_read
from app.services.graph_service import build_graph_for_user

router = APIRouter(prefix="/export", tags=["export"])


@router.get("/graph.json")
async def export_graph_json(
    db: Annotated[AsyncSession, Depends(get_db)],
    x_session_key: Annotated[str | None, Header()] = None,
):
    user = await get_user_for_read(db, x_session_key)
    if not user:
        return JSONResponse({"nodes": [], "edges": [], "error": "no session"}, status_code=400)
    g = await build_graph_for_user(db, user)
    return JSONResponse(content=g.model_dump())
