"""OpenAPI metadata for the existing read API error payloads."""

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    detail: str


DATABASE_UNAVAILABLE = {"model": ErrorDetail, "description": "Historical data is unavailable"}


def not_found(description: str) -> dict:
    return {404: {"model": ErrorDetail, "description": description}}
