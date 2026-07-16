from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_session
from src.exceptions import ErrorBody
from src.health.exceptions import DatabaseUnavailable

router = APIRouter(tags=["health"])


class HealthRead(BaseModel):
    status: str
    database: str


@router.get(
    "/health",
    response_model=HealthRead,
    status_code=200,
    responses={503: {"model": ErrorBody}},
)
async def health(session: Annotated[AsyncSession, Depends(get_session)]) -> HealthRead:
    """Liveness da API + ping no banco. Responde 503 se o banco não responder."""
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable() from exc
    return HealthRead(status="ok", database="ok")
