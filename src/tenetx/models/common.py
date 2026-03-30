"""Common response models."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginationInfo(BaseModel):
    count: int
    rows: int
    limit: int


class APIResponse(BaseModel, Generic[T]):
    success: int
    msg: str
    body: T | None = None
    page: PaginationInfo | None = None
