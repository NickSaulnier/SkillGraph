import hashlib
import secrets

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


async def get_current_user(
    db: AsyncSession,
    session_key: str | None,
) -> tuple[User, str | None]:
    """
    For POST: if session_key missing, create new user and return (user, new_key).
    If session_key provided and valid, return (user, None).
    If session_key provided and invalid, raise 401.
    """
    if session_key:
        r = await db.execute(select(User).where(User.session_key == session_key))
        u = r.scalar_one_or_none()
        if u:
            return u, None
        raise HTTPException(status_code=401, detail="Invalid session key")
    key = secrets.token_urlsafe(24)
    u = User(session_key=key)
    db.add(u)
    await db.commit()
    await db.refresh(u)
    return u, key


async def get_user_for_read(
    db: AsyncSession,
    session_key: str | None,
) -> User | None:
    if not session_key:
        return None
    r = await db.execute(select(User).where(User.session_key == session_key))
    return r.scalar_one_or_none()
def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
