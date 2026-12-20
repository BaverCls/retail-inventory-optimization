"""Versioned read-only routes for the loaded retail dataset."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.api.errors import DATABASE_UNAVAILABLE, not_found
from app.db.session import get_session
from app.schemas.retail import (
    MachineSnapshot,
    OverviewSummary,
    ProductDetail,
    ProductPage,
    ProductPerformanceList,
    ProductWeeklySales,
    WeeklySales,
)
from app.services import retail

router = APIRouter(prefix="/api/v1", tags=["retail data"], responses={503: DATABASE_UNAVAILABLE})
DatabaseSession = Annotated[Session, Depends(get_session)]
ProductId = Annotated[int, Path(ge=0, le=2**31 - 1)]


@router.get("/overview")
def overview(session: DatabaseSession) -> OverviewSummary:
    return retail.overview(session)


@router.get("/overview/weekly-sales")
def weekly_sales(session: DatabaseSession) -> list[WeeklySales]:
    return retail.weekly_sales(session)


@router.get("/overview/machine")
def machine_snapshot(session: DatabaseSession) -> MachineSnapshot:
    return retail.machine_snapshot(session)


@router.get("/overview/products")
def product_performance(session: DatabaseSession) -> ProductPerformanceList:
    return retail.product_performance(session)


@router.get("/products")
def list_products(
    session: DatabaseSession,
    search: Annotated[str, Query(max_length=100)] = "",
    category: Annotated[str, Query(max_length=100)] = "",
    page: Annotated[int, Query(ge=1, le=1_000_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 8,
) -> ProductPage:
    return retail.list_products(session, search, category, page, page_size)


@router.get("/products/{product_id}", responses=not_found("Product not found"))
def product_detail(product_id: ProductId, session: DatabaseSession) -> ProductDetail:
    result = retail.product_detail(session, product_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return result


@router.get("/products/{product_id}/weekly-sales", responses=not_found("Product not found"))
def product_weekly_sales(
    product_id: ProductId, session: DatabaseSession
) -> list[ProductWeeklySales]:
    result = retail.product_weekly_sales(session, product_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return result
