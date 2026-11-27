"""Unit tests for canonical PaginatedResponse and sort allowlist validation."""

from __future__ import annotations

import pytest

from app.core.exceptions import ValidationAppError
from app.core.pagination import PaginatedResponse, PaginationParams


def test_paginated_response_totals() -> None:
    empty = PaginatedResponse[str].create(items=[], total=0, page=1, page_size=20)
    assert empty.total_pages == 0

    exact = PaginatedResponse[int].create(items=[1, 2], total=40, page=1, page_size=20)
    assert exact.total_pages == 2

    partial = PaginatedResponse[int].create(items=[1], total=41, page=3, page_size=20)
    assert partial.total_pages == 3


def test_pagination_sort_by_allowlist_validation() -> None:
    params_ok = PaginationParams(page=2, page_size=10, sort_by="published_at", sort_order="asc")
    assert params_ok.offset == 10
    assert params_ok.limit == 10
    assert params_ok.validate_sort_by({"published_at", "total_score"}) == "published_at"

    params_none = PaginationParams(page=1, page_size=20, sort_by=None, sort_order="desc")
    assert params_none.validate_sort_by({"published_at"}, default="published_at") == "published_at"

    params_bad = PaginationParams(
        page=1, page_size=20, sort_by="drop_table_users", sort_order="desc"
    )
    with pytest.raises(ValidationAppError) as exc_info:
        params_bad.validate_sort_by({"published_at", "total_score"})
    assert exc_info.value.status_code == 422
    assert exc_info.value.errors[0].field == "query.sort_by"
