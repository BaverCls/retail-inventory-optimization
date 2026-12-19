from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.analyst import answer

router = APIRouter(prefix="/api/v1/analyst", tags=["analyst"])


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=500, pattern=r"\S")


class Answer(BaseModel):
    status: Literal["ok", "not_configured", "provider_error", "data_unavailable", "unsupported"]
    view: str | None = None
    columns: list[str] = Field(default_factory=list)
    rows: list[list[object]] = Field(default_factory=list)
    truncated: bool = False
    explanation: str | None = None


@router.post("/query", response_model=Answer)
def query(payload: Question):
    return answer(payload.question.strip())
