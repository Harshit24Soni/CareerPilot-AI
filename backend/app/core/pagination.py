"""Canonical pagination parameters and envelope matching API_DESIGN.md §1.1."""

from __future__ import annotations

import math
from collections.abc import Set as AbstractSet
from typing import Generic, Literal, TypeVar

from fastapi import Query
from pydantic import BaseModel, Field

from app.core.exceptions import ErrorItem, ValidationAppError

T = TypeVar("T")


class PaginationParams:
    """FastAPI dependency parsing `page`, `page_size`, `sort_by`, and `sort_order`."""

    def __init__(
        self,
        page: int = Query(1, ge=1, description="1-indexed page number"),
        page_size: int = Query(20, ge=1, le=100, description="Items per page (1..100)"),
        sort_by: str | None = Query(None, description="Allowlisted sort column"),
        sort_order: Literal["asc", "desc"] = Query("desc", description="Sort direction"),
    ) -> None:
        self.page = page
        self.page_size = page_size
        self.sort_by = sort_by
        self.sort_order = sort_order

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size

    def validate_sort_by(
        self, allowed_fields: AbstractSet[str], default: str | None = None
    ) -> str | None:
        """Validate `sort_by` against an explicit endpoint allowlist (422 on unknown field)."""
        if self.sort_by is None:
            return default
        if self.sort_by not in allowed_fields:
            allowed_sorted = ", ".join(sorted(allowed_fields))
            raise ValidationAppError(
                detail=f"Invalid sort_by value '{self.sort_by}'.",
                errors=[
                    ErrorItem(
                        field="query.sort_by",
                        code="invalid_sort_field",
                        message=f"Allowed sort fields: {allowed_sorted}",
                    )
                ],
            )
        return self.sort_by


class PaginatedResponse(BaseModel, Generic[T]):
    """Canonical paginated response envelope."""

    items: list[T]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total_pages: int = Field(ge=0)

    @classmethod
    def create(
        cls,
        *,
        items: list[T],
        total: int,
        page: int,
        page_size: int,
    ) -> PaginatedResponse[T]:
        total_pages = 0 if total == 0 else math.ceil(total / page_size)
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )
